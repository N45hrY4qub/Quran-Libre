import os
import json
import traceback
import uno
import unohelper
from com.sun.star.lang import XComponent
from com.sun.star.task import XJobExecutor
from com.sun.star.ui import (
    XUIElementFactory,
    XUIElement,
    XToolPanel,
    XSidebarPanel,
    LayoutSize,
)
from com.sun.star.ui.UIElementType import TOOLPANEL
from com.sun.star.awt import (
    XActionListener,
    XTextListener,
    XItemListener,
    XWindowListener,
    Point,
    Size,
)

FONT_NAME = "KFGQPC HAFS Uthmanic Script"
BRACKET_FONT_NAME = "Traditional Arabic"
FONT_SIZE = 18.0
PANEL_URL = "private:resource/toolpanel/QuranLibre/MainPanel"
LOG_PATH = r"C:\QuranLibre\error.log"


def log_error(msg):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(msg + "\n---\n")
    except Exception:
        pass


def get_extension_dir():
    return os.path.dirname(os.path.abspath(__file__))


def load_quran_data():
    json_path = os.path.join(get_extension_dir(), "quran.json")
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def to_arabic_digits(num):
    trans = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
    return str(num).translate(trans)


def build_quran_string(ayat_list, use_brackets=False, surah_ref=""):
    RLM = "\u200F"
    parts = []
    for num, txt in ayat_list:
        clean_txt = txt.replace("\u06DD", "").strip()
        parts.append(f"{clean_txt} {to_arabic_digits(num)}")
    seg = " ".join(parts)

    if use_brackets:
        seg = f"{RLM}\uFD3F{RLM}{seg}{RLM}\uFD3E{RLM}"

    if surah_ref:
        seg = f"{seg} {RLM}[{surah_ref}]{RLM}"

    return seg


def insert_ayat_text(
    ctx,
    ayat_list,
    font_size=FONT_SIZE,
    use_brackets=False,
    surah_ref="",
):
    desktop = ctx.ServiceManager.createInstanceWithContext(
        "com.sun.star.frame.Desktop", ctx
    )
    doc = desktop.getCurrentComponent()
    if not doc:
        return

    # 1. LIBREOFFICE WRITER
    if doc.supportsService("com.sun.star.text.TextDocument"):
        controller = doc.getCurrentController()
        view_cursor = controller.getViewCursor()
        text_obj = doc.getText()
        t_cursor = text_obj.createTextCursorByRange(view_cursor.getStart())

        try:
            t_cursor.WritingMode = 2  # RL_TB
            t_cursor.ParaAdjust = 1   # Right align
        except Exception:
            pass

        RLM = "\u200F"

        if use_brackets:
            buka = f"{RLM}\uFD3F{RLM}"
            text_obj.insertString(t_cursor, buka, False)
            t_cursor.goLeft(len(buka), True)
            t_cursor.CharFontNameComplex = BRACKET_FONT_NAME
            t_cursor.CharFontName = BRACKET_FONT_NAME
            t_cursor.CharHeightComplex = float(font_size)
            t_cursor.CharHeight = float(font_size)
            t_cursor.collapseToEnd()

        parts = []
        for num, txt in ayat_list:
            clean_txt = txt.replace("\u06DD", "").strip()
            parts.append(f"{clean_txt} {to_arabic_digits(num)}")
        seg_arab = " ".join(parts)

        text_obj.insertString(t_cursor, seg_arab, False)
        t_cursor.goLeft(len(seg_arab), True)
        t_cursor.CharFontNameComplex = FONT_NAME
        t_cursor.CharFontName = FONT_NAME
        t_cursor.CharHeightComplex = float(font_size)
        t_cursor.CharHeight = float(font_size)
        t_cursor.collapseToEnd()

        if use_brackets:
            tutup = f"{RLM}\uFD3E{RLM}"
            text_obj.insertString(t_cursor, tutup, False)
            t_cursor.goLeft(len(tutup), True)
            t_cursor.CharFontNameComplex = BRACKET_FONT_NAME
            t_cursor.CharFontName = BRACKET_FONT_NAME
            t_cursor.CharHeightComplex = float(font_size)
            t_cursor.CharHeight = float(font_size)
            t_cursor.collapseToEnd()

        if surah_ref:
            ref_text = f" {RLM}[{surah_ref}]{RLM} "
            text_obj.insertString(t_cursor, ref_text, False)
            t_cursor.goLeft(len(ref_text), True)
            t_cursor.CharFontNameComplex = BRACKET_FONT_NAME
            t_cursor.CharFontName = BRACKET_FONT_NAME
            t_cursor.CharHeightComplex = max(12.0, float(font_size) * 0.85)
            t_cursor.CharHeight = max(12.0, float(font_size) * 0.85)
            t_cursor.collapseToEnd()

        try:
            t_cursor.WritingMode = 2
            t_cursor.ParaAdjust = 1
        except Exception:
            pass

        view_cursor.gotoRange(t_cursor, False)

    # 2. LIBREOFFICE CALC
    elif doc.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
        sel = doc.getCurrentSelection()
        if not sel:
            return
        cell = (
            sel
            if sel.supportsService("com.sun.star.sheet.SheetCell")
            else sel.getCellByPosition(0, 0)
        )
        full_text = build_quran_string(ayat_list, use_brackets, surah_ref)

        cell.setString(full_text)
        cell.CharFontNameComplex = FONT_NAME
        cell.CharFontName = FONT_NAME
        cell.CharHeightComplex = float(font_size)
        cell.CharHeight = float(font_size)
        cell.IsTextWrapped = True
        cell.WritingMode = 2
        cell.HoriJustify = 3

    # 3. LIBREOFFICE IMPRESS
    elif doc.supportsService("com.sun.star.presentation.PresentationDocument"):
        controller = doc.getCurrentController()
        page = controller.getCurrentPage()
        full_text = build_quran_string(ayat_list, use_brackets, surah_ref)

        shape = doc.createInstance("com.sun.star.drawing.TextShape")
        page.add(shape)

        shape.setPosition(Point(2000, 3000))
        shape.setSize(Size(22000, 6000))
        shape.TextAutoGrowHeight = True
        shape.TextHorizontalAdjust = 0

        text_obj = shape.getText()
        t_cursor = text_obj.createTextCursor()
        text_obj.insertString(t_cursor, full_text, False)
        t_cursor.goLeft(len(full_text), True)
        t_cursor.CharFontNameComplex = FONT_NAME
        t_cursor.CharFontName = FONT_NAME
        t_cursor.CharHeightComplex = float(font_size)
        t_cursor.CharHeight = float(font_size)
        t_cursor.ParaAdjust = 1
        t_cursor.WritingMode = 2


class PanelController:
    def __init__(self, container, ctx, quran_data, all_surah_keys):
        self.container = container
        self.ctx = ctx
        self.quran_data = quran_data
        self.all_surah_keys = all_surah_keys
        self.filtered_keys = list(all_surah_keys)
        self._updating = False

    def format_surah_label(self, key):
        info = self.quran_data[key]
        nama_latin = info.get("name_latin") or f"Surah {key}"
        nama_arab = info.get("name", "")
        if nama_arab:
            return f"{key}. {nama_latin} ({nama_arab})"
        return f"{key}. {nama_latin}"

    def get_current_total_ayat(self):
        cb = self.container.getControl("cbSurah")
        idx = cb.getSelectedItemPos()
        if 0 <= idx < len(self.filtered_keys):
            key = self.filtered_keys[idx]
            return len(self.quran_data[key].get("text", []))
        return 0

    def update_surah_info(self, reset_range=True):
        total = self.get_current_total_ayat()
        lbl_info = self.container.getControl("lblInfo")
        if total > 0:
            lbl_info.setText(f"Total: {total} ayat")
        else:
            lbl_info.setText("Surah tidak ditemukan")

        if reset_range and total > 0:
            self._updating = True
            try:
                self.container.getControl("tfAwal").setText("1")
                self.container.getControl("tfAkhir").setText(str(total))
            finally:
                self._updating = False

    def filter_surah(self, query):
        q = query.strip().lower()
        new_keys = []
        for k in self.all_surah_keys:
            info = self.quran_data[k]
            nama_latin = (info.get("name_latin") or "").lower()
            nama_arab = (info.get("name") or "").lower()
            if not q or q in k or q in nama_latin or q in nama_arab:
                new_keys.append(k)

        self.filtered_keys = new_keys
        cb = self.container.getControl("cbSurah")
        cb_model = cb.getModel()
        cb_model.StringItemList = tuple(
            self.format_surah_label(k) for k in self.filtered_keys
        )
        cb_model.SelectedItems = (0,) if self.filtered_keys else ()
        self.update_surah_info(reset_range=True)

    def _clamp_field(self, control_name):
        if self._updating:
            return
        total = self.get_current_total_ayat()
        if total <= 0:
            return
        ctrl = self.container.getControl(control_name)
        raw = ctrl.getText().strip()
        if not raw:
            return
        if raw.isdigit():
            if int(raw) > total:
                self._updating = True
                try:
                    ctrl.setText(str(total))
                finally:
                    self._updating = False
        else:
            digits = "".join(ch for ch in raw if ch.isdigit())
            self._updating = True
            try:
                ctrl.setText(digits)
            finally:
                self._updating = False

    def clamp_ayat_awal(self):
        self._clamp_field("tfAwal")

    def clamp_ayat_akhir(self):
        self._clamp_field("tfAkhir")

    def do_insert(self):
        cb = self.container.getControl("cbSurah")
        idx = cb.getSelectedItemPos()
        if idx < 0 or idx >= len(self.filtered_keys):
            return

        surah_key = self.filtered_keys[idx]
        surah_info = self.quran_data[surah_key]
        texts = surah_info.get("text", [])
        total_ayat = len(texts)
        if total_ayat == 0:
            return

        try:
            ayat_awal = int(self.container.getControl("tfAwal").getText().strip())
        except ValueError:
            ayat_awal = 1

        try:
            ayat_akhir = int(self.container.getControl("tfAkhir").getText().strip())
        except ValueError:
            ayat_akhir = total_ayat

        try:
            font_size = float(self.container.getControl("tfFontSize").getText().strip())
            if font_size < 6.0 or font_size > 72.0:
                font_size = FONT_SIZE
        except ValueError:
            font_size = FONT_SIZE

        ayat_awal = max(1, min(ayat_awal, total_ayat))
        ayat_akhir = max(ayat_awal, min(ayat_akhir, total_ayat))

        use_brackets = bool(self.container.getControl("chkBrackets").getState())
        include_surah = bool(self.container.getControl("chkSurahName").getState())

        surah_ref = ""
        if include_surah:
            nama_arab = (
                surah_info.get("name")
                or surah_info.get("name_latin")
                or f"سورة {surah_key}"
            )
            if ayat_awal == ayat_akhir:
                surah_ref = f"{nama_arab}: {to_arabic_digits(ayat_awal)}"
            else:
                surah_ref = (
                    f"{nama_arab}: {to_arabic_digits(ayat_awal)}-{to_arabic_digits(ayat_akhir)}"
                )

        ayat_list = [(i, texts[i - 1]) for i in range(ayat_awal, ayat_akhir + 1)]
        insert_ayat_text(self.ctx, ayat_list, font_size, use_brackets, surah_ref)


class SearchListener(unohelper.Base, XTextListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def textChanged(self, event):
        try:
            self.ctrl.filter_surah(self.ctrl.container.getControl("tfSearch").getText())
        except Exception:
            log_error(traceback.format_exc())

    def disposing(self, event):
        pass


class SurahSelectListener(unohelper.Base, XItemListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def itemStateChanged(self, event):
        try:
            self.ctrl.update_surah_info(reset_range=True)
        except Exception:
            log_error(traceback.format_exc())

    def disposing(self, event):
        pass


class AyatAwalListener(unohelper.Base, XTextListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def textChanged(self, event):
        try:
            self.ctrl.clamp_ayat_awal()
        except Exception:
            log_error(traceback.format_exc())

    def disposing(self, event):
        pass


class AyatAkhirListener(unohelper.Base, XTextListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def textChanged(self, event):
        try:
            self.ctrl.clamp_ayat_akhir()
        except Exception:
            log_error(traceback.format_exc())

    def disposing(self, event):
        pass


class InsertListener(unohelper.Base, XActionListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def actionPerformed(self, event):
        try:
            self.ctrl.do_insert()
        except Exception:
            log_error(traceback.format_exc())

    def disposing(self, event):
        pass


def _make_control(ctx, smgr, model_service, ctrl_service):
    model = smgr.createInstanceWithContext(model_service, ctx)
    ctrl = smgr.createInstanceWithContext(ctrl_service, ctx)
    ctrl.setModel(model)
    return model, ctrl


def _style_font(model, name="Segoe UI", height=9.5, weight=100.0, color=0x1F2937):
    try:
        model.FontName = name
        model.FontHeight = float(height)
        model.FontWeight = float(weight)
        model.TextColor = color
    except Exception:
        pass


def build_controls_into_container(ctx, container, quran_data, surah_keys):
    smgr = ctx.ServiceManager

    # Latar belakang container lembut
    try:
        container.getModel().BackgroundColor = 0xF7F9FC
    except Exception:
        pass

    W = 236
    X = 12
    y = 12

    # --- HEADER MODERN ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "Mushaf Utsmani"
    m.BackgroundColor = 0x0F6B4E
    m.Align = 1  # Center
    _style_font(m, height=11.0, weight=150.0, color=0xFFFFFF)
    container.addControl("lblHeader", c)
    c.setPosSize(X, y, W, 32, 15)
    y += 42

    # --- PENCARIAN SURAH ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "Cari Surah"
    _style_font(m, height=9.0, weight=150.0, color=0x374151)
    container.addControl("lblSearch", c)
    c.setPosSize(X, y, W, 20, 15)
    y += 22

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlEditModel",
        "com.sun.star.awt.UnoControlEdit",
    )
    m.BackgroundColor = 0xFFFFFF
    _style_font(m, height=9.5, weight=100.0, color=0x111827)
    container.addControl("tfSearch", c)
    c.setPosSize(X, y, W, 28, 15)
    y += 38

    # --- PILIH SURAH ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "Pilih Surah"
    _style_font(m, height=9.0, weight=150.0, color=0x374151)
    container.addControl("lblSurah", c)
    c.setPosSize(X, y, W, 20, 15)
    y += 22

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlListBoxModel",
        "com.sun.star.awt.UnoControlListBox",
    )
    m.Dropdown = True
    m.BackgroundColor = 0xFFFFFF
    m.StringItemList = tuple(
        f"{k}. {quran_data[k].get('name_latin', f'Surah {k}')} ({quran_data[k].get('name', '')})"
        for k in surah_keys
    )
    m.SelectedItems = (0,)
    _style_font(m, height=9.5, weight=100.0, color=0x111827)
    container.addControl("cbSurah", c)
    c.setPosSize(X, y, W, 28, 15)
    y += 32

    total_awal = len(quran_data[surah_keys[0]].get("text", [])) if surah_keys else 0
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = f"Total: {total_awal} ayat"
    _style_font(m, height=8.5, weight=100.0, color=0x0F6B4E)
    container.addControl("lblInfo", c)
    c.setPosSize(X, y, W, 20, 15)
    y += 26

    # --- GARIS PEMISAH ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedLineModel",
        "com.sun.star.awt.UnoControlFixedLine",
    )
    container.addControl("line1", c)
    c.setPosSize(X, y, W, 6, 15)
    y += 14

    # --- AYAT AWAL & AKHIR ---
    half = 110
    gap = 16

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "Ayat Awal"
    _style_font(m, height=9.0, weight=150.0, color=0x374151)
    container.addControl("lblAwal", c)
    c.setPosSize(X, y, half, 20, 15)

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "Ayat Akhir"
    _style_font(m, height=9.0, weight=150.0, color=0x374151)
    container.addControl("lblAkhir", c)
    c.setPosSize(X + half + gap, y, half, 20, 15)
    y += 22

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlEditModel",
        "com.sun.star.awt.UnoControlEdit",
    )
    m.Text = "1"
    m.BackgroundColor = 0xFFFFFF
    _style_font(m, height=9.5, weight=100.0, color=0x111827)
    container.addControl("tfAwal", c)
    c.setPosSize(X, y, half, 28, 15)

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlEditModel",
        "com.sun.star.awt.UnoControlEdit",
    )
    m.Text = str(total_awal)
    m.BackgroundColor = 0xFFFFFF
    _style_font(m, height=9.5, weight=100.0, color=0x111827)
    container.addControl("tfAkhir", c)
    c.setPosSize(X + half + gap, y, half, 28, 15)
    y += 38

    # --- UKURAN FONT ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "Ukuran Font"
    _style_font(m, height=9.0, weight=150.0, color=0x374151)
    container.addControl("lblFontSize", c)
    c.setPosSize(X, y, W, 20, 15)
    y += 22

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlEditModel",
        "com.sun.star.awt.UnoControlEdit",
    )
    m.Text = str(int(FONT_SIZE))
    m.BackgroundColor = 0xFFFFFF
    _style_font(m, height=9.5, weight=100.0, color=0x111827)
    container.addControl("tfFontSize", c)
    c.setPosSize(X, y, 80, 28, 15)

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedTextModel",
        "com.sun.star.awt.UnoControlFixedText",
    )
    m.Label = "pt (6–72)"
    _style_font(m, height=9.0, weight=100.0, color=0x6B7280)
    container.addControl("lblPt", c)
    c.setPosSize(X + 90, y + 4, 120, 22, 15)
    y += 40

    # --- GARIS PEMISAH ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlFixedLineModel",
        "com.sun.star.awt.UnoControlFixedLine",
    )
    container.addControl("line2", c)
    c.setPosSize(X, y, W, 6, 15)
    y += 14

    # --- OPSI FORMAT ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlCheckBoxModel",
        "com.sun.star.awt.UnoControlCheckBox",
    )
    m.Label = "Kurung ornamen ayat"
    m.State = 1
    _style_font(m, height=9.2, weight=100.0, color=0x1F2937)
    container.addControl("chkBrackets", c)
    c.setPosSize(X, y, W, 24, 15)
    y += 28

    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlCheckBoxModel",
        "com.sun.star.awt.UnoControlCheckBox",
    )
    m.Label = "Sertakan nama surah Arab"
    m.State = 1
    _style_font(m, height=9.2, weight=100.0, color=0x1F2937)
    container.addControl("chkSurahName", c)
    c.setPosSize(X, y, W, 24, 15)
    y += 38

    # --- TOMBOL UTAMA ---
    m, c = _make_control(
        ctx,
        smgr,
        "com.sun.star.awt.UnoControlButtonModel",
        "com.sun.star.awt.UnoControlButton",
    )
    m.Label = "Sisipkan Ayat"
    m.DefaultButton = True
    m.BackgroundColor = 0x0F6B4E
    _style_font(m, height=10.0, weight=150.0, color=0xFFFFFF)
    container.addControl("btnInsert", c)
    c.setPosSize(X, y, W, 38, 15)

def relayout_controls(container, width):
    """Sesuaikan lebar dan posisi semua kontrol secara otomatis saat panel di-resize."""
    try:
        if not container or width <= 0:
            return
        pad = 12
        # Minimal lebar isi 180px agar kontrol tidak bertumpuk saat panel terlalu sempit
        W = max(180, int(width) - (pad * 2))
        gap = 12
        half = max(80, (W - gap) // 2)

        def _resize(name, x, w):
            ctrl = container.getControl(name)
            if ctrl:
                pos = ctrl.getPosSize()
                ctrl.setPosSize(x, pos.Y, w, pos.Height, 15)

        # Kontrol satu kolom penuh
        for name in (
            "lblHeader",
            "lblSearch",
            "tfSearch",
            "lblSurah",
            "cbSurah",
            "lblInfo",
            "line1",
            "lblFontSize",
            "line2",
            "chkBrackets",
            "chkSurahName",
            "btnInsert",
        ):
            _resize(name, pad, W)

        # Kontrol dua kolom (Ayat Awal & Ayat Akhir)
        _resize("lblAwal", pad, half)
        _resize("tfAwal", pad, half)
        _resize("lblAkhir", pad + half + gap, half)
        _resize("tfAkhir", pad + half + gap, half)

        # Baris Ukuran Font (kotak angka + teks pt)
        font_box_w = min(84, max(60, W // 3))
        _resize("tfFontSize", pad, font_box_w)
        _resize("lblPt", pad + font_box_w + 10, max(60, W - font_box_w - 10))
    except Exception:
        log_error(traceback.format_exc())


class ResizeListener(unohelper.Base, XWindowListener):
    def __init__(self, container):
        self.container = container

    def windowResized(self, event):
        relayout_controls(self.container, event.Width)

    def windowMoved(self, event):
        pass

    def windowShown(self, event):
        try:
            ps = self.container.getPosSize()
            relayout_controls(self.container, ps.Width)
        except Exception:
            pass

    def windowHidden(self, event):
        pass

    def disposing(self, event):
        pass

def attach_listeners(container, ctrl):
    container.getControl("tfSearch").addTextListener(SearchListener(ctrl))
    container.getControl("cbSurah").addItemListener(SurahSelectListener(ctrl))
    container.getControl("tfAwal").addTextListener(AyatAwalListener(ctrl))
    container.getControl("tfAkhir").addTextListener(AyatAkhirListener(ctrl))
    container.getControl("btnInsert").addActionListener(InsertListener(ctrl))


class QuranLibrePanel(unohelper.Base, XUIElement, XToolPanel, XSidebarPanel, XComponent):
    def __init__(self, ctx, frame, parent_window):
        self.ctx = ctx
        self.frame = frame
        self.parent_window = parent_window
        self.container = None
        try:
            self.quran_data = load_quran_data()
            self.surah_keys = sorted(self.quran_data.keys(), key=lambda x: int(x))

            smgr = ctx.ServiceManager
            toolkit = smgr.createInstanceWithContext("com.sun.star.awt.Toolkit", ctx)

            self.model = smgr.createInstanceWithContext(
                "com.sun.star.awt.UnoControlContainerModel", ctx
            )
            self.container = smgr.createInstanceWithContext(
                "com.sun.star.awt.UnoControlContainer", ctx
            )
            self.container.setModel(self.model)
            self.container.createPeer(toolkit, parent_window)
            self.container.setPosSize(0, 0, 260, 420, 15)

            build_controls_into_container(
                ctx, self.container, self.quran_data, self.surah_keys
            )
            self.container.setVisible(True)

            self.ctrl = PanelController(
                self.container, ctx, self.quran_data, self.surah_keys
            )
            attach_listeners(self.container, self.ctrl)
        except Exception:
            log_error(traceback.format_exc())
	
	self.resize_listener = ResizeListener(self.container)
        self.container.addWindowListener(self.resize_listener)
        relayout_controls(self.container, self.container.getPosSize().Width)

    # XUIElement
    def getFrame(self):
        return self.frame

    def getResourceURL(self):
        return PANEL_URL

    def getType(self):
        return TOOLPANEL

    def getRealInterface(self):
        return self

    # XToolPanel
    def getWindow(self):
        if self.container:
            peer = self.container.getPeer()
            return peer if peer else self.container
        return None

    def createAccessible(self, parent):
        if self.container:
            return self.container.getAccessibleContext()
        return None

    # XSidebarPanel
    def getHeightForWidth(self, width):
        return LayoutSize(420, 420, 420)

    def getMinimalWidth(self):
        return 220

    # XComponent
    def dispose(self):
        if self.container:
            self.container.dispose()

    def addEventListener(self, listener):
        pass

    def removeEventListener(self, listener):
        pass


class QuranLibreSidebarFactory(unohelper.Base, XUIElementFactory):
    def __init__(self, ctx):
        self.ctx = ctx

    def createUIElement(self, resource_url, args):
        if resource_url != PANEL_URL:
            return None
        frame = None
        parent_window = None
        for prop in args:
            if prop.Name == "Frame":
                frame = prop.Value
            elif prop.Name == "ParentWindow":
                parent_window = prop.Value
        return QuranLibrePanel(self.ctx, frame, parent_window)


class QuranLibreJob(unohelper.Base, XJobExecutor):
    def __init__(self, ctx):
        self.ctx = ctx

    def trigger(self, args):
        try:
            desktop = self.ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", self.ctx
            )
            frame = desktop.getCurrentFrame()
            controller = frame.getController() if frame else None
            if controller and hasattr(controller, "getSidebar"):
                sidebar = controller.getSidebar()
                if sidebar:
                    sidebar.setVisible(True)
                    sidebar.showDecks(True)
                    decks = sidebar.getDecks()
                    if decks.hasByName("QuranLibreDeck"):
                        decks.getByName("QuranLibreDeck").activate(True)
        except Exception:
            log_error(traceback.format_exc())


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(
    QuranLibreSidebarFactory,
    "com.quranlibre.SidebarFactory",
    ("com.sun.star.ui.UIElementFactory",),
)
g_ImplementationHelper.addImplementation(
    QuranLibreJob,
    "com.quranlibre.QuranDialog",
    ("com.sun.star.task.Job",),
)