import os
import urllib.request
import threading
import os
import json
import traceback
import uno
import unohelper

from com.sun.star.ui import XUIElementFactory, XUIElement, XToolPanel, XSidebarPanel, LayoutSize
from com.sun.star.frame import XDispatchProvider, XDispatch
from com.sun.star.lang import XServiceInfo, XComponent
from com.sun.star.awt import (
    XActionListener,
    XTextListener,
    XItemListener,
    XWindowListener,
    Point,
    Size,
)
from com.sun.star.beans import PropertyValue

# ---------------------------------------------------------
# KONFIGURASI & UTILITAS
# ---------------------------------------------------------
EXT_DIR = os.path.dirname(os.path.abspath(__file__))
QURAN_JSON_PATH = os.path.join(EXT_DIR, "quran.json")
LOG_PATH = os.path.join(os.path.expanduser("~"), "quranlibre_error.log")

COLOR_PRIMARY = 0x0F6B4E      # Hijau Zamrud
COLOR_PRIMARY_TEXT = 0xFFFFFF
COLOR_BG = 0xF7F9F8
COLOR_TEXT = 0x1E2923
COLOR_MUTED = 0x5A6B63

_ARABIC_DIGITS = str.maketrans(
    "0123456789",
    "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669",
)


_SURAH_NAMES_ID = {
    1: "Al-Fatihah", 2: "Al-Baqarah", 3: "Ali 'Imran", 4: "An-Nisa'",
    5: "Al-Ma'idah", 6: "Al-An'am", 7: "Al-A'raf", 8: "Al-Anfal",
    9: "At-Taubah", 10: "Yunus", 11: "Hud", 12: "Yusuf",
    13: "Ar-Ra'd", 14: "Ibrahim", 15: "Al-Hijr", 16: "An-Nahl",
    17: "Al-Isra'", 18: "Al-Kahf", 19: "Maryam", 20: "Taha",
    21: "Al-Anbiya'", 22: "Al-Hajj", 23: "Al-Mu'minun", 24: "An-Nur",
    25: "Al-Furqan", 26: "Asy-Syu'ara'", 27: "An-Naml", 28: "Al-Qasas",
    29: "Al-'Ankabut", 30: "Ar-Rum", 31: "Luqman", 32: "As-Sajdah",
    33: "Al-Ahzab", 34: "Saba'", 35: "Fatir", 36: "Yasin",
    37: "As-Saffat", 38: "Sad", 39: "Az-Zumar", 40: "Gafir",
    41: "Fussilat", 42: "Asy-Syura", 43: "Az-Zukhruf", 44: "Ad-Dukhan",
    45: "Al-Jasiyah", 46: "Al-Ahqaf", 47: "Muhammad", 48: "Al-Fath",
    49: "Al-Hujurat", 50: "Qaf", 51: "Az-Zariyat", 52: "At-Tur",
    53: "An-Najm", 54: "Al-Qamar", 55: "Ar-Rahman", 56: "Al-Waqi'ah",
    57: "Al-Hadid", 58: "Al-Mujadalah", 59: "Al-Hasyr", 60: "Al-Mumtahanah",
    61: "As-Saff", 62: "Al-Jumu'ah", 63: "Al-Munafiqun", 64: "At-Tagabun",
    65: "At-Talaq", 66: "At-Tahrim", 67: "Al-Mulk", 68: "Al-Qalam",
    69: "Al-Haqqah", 70: "Al-Ma'arij", 71: "Nuh", 72: "Al-Jinn",
    73: "Al-Muzzammil", 74: "Al-Muddassir", 75: "Al-Qiyamah", 76: "Al-Insan",
    77: "Al-Mursalat", 78: "An-Naba'", 79: "An-Nazi'at", 80: "'Abasa",
    81: "At-Takwir", 82: "Al-Infitar", 83: "Al-Mutaffifin", 84: "Al-Insyiqaq",
    85: "Al-Buruj", 86: "At-Tariq", 87: "Al-A'la", 88: "Al-Gasyiyah",
    89: "Al-Fajr", 90: "Al-Balad", 91: "Asy-Syams", 92: "Al-Lail",
    93: "Ad-Duha", 94: "Asy-Syarh", 95: "At-Tin", 96: "Al-'Alaq",
    97: "Al-Qadr", 98: "Al-Bayyinah", 99: "Az-Zalzalah", 100: "Al-'Adiyat",
    101: "Al-Qari'ah", 102: "At-Takasur", 103: "Al-'Asr", 104: "Al-Humazah",
    105: "Al-Fil", 106: "Quraisy", 107: "Al-Ma'un", 108: "Al-Kausar",
    109: "Al-Kafirun", 110: "An-Nasr", 111: "Al-Lahab", 112: "Al-Ikhlas",
    113: "Al-Falaq", 114: "An-Nas",
}


def to_arabic_digits(num):
    return str(num).translate(_ARABIC_DIGITS)


def log_error(msg):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


def load_quran_data():
    if not os.path.exists(QURAN_JSON_PATH):
        return []
    with open(QURAN_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        if "surahs" in data and isinstance(data["surahs"], list):
            return data["surahs"]
        return list(data.values())
    return data


def get_surah_field(surah, keys, default=""):
    for k in keys:
        if k in surah and surah[k] is not None:
            return surah[k]
    return default


def get_surah_verses(surah):
    verses = get_surah_field(surah, ["verses", "ayahs", "ayat", "ayah", "items", "data", "text"], [])
    if isinstance(verses, dict):
        try:
            return [verses[k] for k in sorted(verses.keys(), key=lambda x: int(x))]
        except Exception:
            return list(verses.values())
    return verses


def get_verse_text(v):
    if isinstance(v, dict):
        return get_surah_field(v, ["text", "arab", "arabic", "uthmani", "content"], "")
    return str(v)


def create_prop(name, value):
    p = PropertyValue()
    p.Name = name
    p.Value = value
    return p


# ---------------------------------------------------------
# FUNGSI RELAYOUT OTOMATIS (AUTO-RESIZE)
# ---------------------------------------------------------
def relayout_controls(container, width):
    try:
        if not container or width <= 0:
            return
        pad = 12
        W = max(180, int(width) - (pad * 2))
        gap = 12
        half = max(80, (W - gap) // 2)

        def _resize(name, x, w):
            ctrl = container.getControl(name)
            if ctrl:
                pos = ctrl.getPosSize()
                ctrl.setPosSize(x, pos.Y, w, pos.Height, 15)

        for name in (
            "lblHeader",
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

        _resize("lblAwal", pad, half)
        _resize("tfAwal", pad, half)
        _resize("lblAkhir", pad + half + gap, half)
        _resize("tfAkhir", pad + half + gap, half)

        font_box_w = min(84, max(60, W // 3))
        _resize("tfFontSize", pad, font_box_w)
        _resize("lblPt", pad + font_box_w + 10, max(60, W - font_box_w - 10))
    except Exception:
        log_error(traceback.format_exc())


# ---------------------------------------------------------
# LISTENER KONTROL UI
# ---------------------------------------------------------

_TRANS_ID_CACHE = None

def _load_translation_id():
    global _TRANS_ID_CACHE
    if _TRANS_ID_CACHE is not None:
        return _TRANS_ID_CACHE
    _TRANS_ID_CACHE = {}
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        tpath = os.path.join(base_dir, "indonesian_affairs.json")
        if os.path.exists(tpath):
            with open(tpath, "r", encoding="utf-8") as tf:
                raw = json.load(tf)
            for s_key, items in raw.items():
                s_map = {}
                for it in items:
                    v = it.get("verse")
                    t = it.get("text", "")
                    if v is not None:
                        s_map[int(v)] = t
                _TRANS_ID_CACHE[str(s_key)] = s_map
    except Exception:
        pass
    return _TRANS_ID_CACHE

def _get_translation_id(surah_num, verse_num):
    data = _load_translation_id()
    return data.get(str(surah_num), {}).get(int(verse_num), "")

class ResizeListener(unohelper.Base, XWindowListener):
    def __init__(self, container):
        self.container = container

    def windowResized(self, event):
        try:
            log_error(f"windowResized: {event.Width}x{event.Height}")
            w = max(220, event.Width)
            h = max(400, event.Height)
            self.container.setPosSize(0, 0, w, h, 15)
            self.container.setVisible(True)
            relayout_controls(self.container, w)
        except Exception:
            log_error(traceback.format_exc())

    def windowMoved(self, event):
        pass

    def windowShown(self, event):
        try:
            ps = self.container.getPosSize()
            w = max(220, ps.Width)
            h = max(400, ps.Height)
            self.container.setPosSize(0, 0, w, h, 15)
            self.container.setVisible(True)
            relayout_controls(self.container, w)
        except Exception:
            log_error(traceback.format_exc())

    def windowHidden(self, event):
        pass

    def disposing(self, event):
        pass


class SearchTextListener(unohelper.Base, XTextListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def textChanged(self, event):
        self.ctrl.filter_surahs()

    def disposing(self, event):
        pass


class SurahItemListener(unohelper.Base, XItemListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def itemStateChanged(self, event):
        self.ctrl.on_surah_selected()

    def disposing(self, event):
        pass



class DownloadFontsActionListener(unohelper.Base, XActionListener):
    def __init__(self, controller):
        self.controller = controller

    def actionPerformed(self, event):
        try:
            btn = event.Source
            t = threading.Thread(target=_on_download_fonts, args=(btn,), daemon=True)
            t.start()
        except Exception:
            pass

    def disposing(self, source):
        pass

class InsertActionListener(unohelper.Base, XActionListener):
    def __init__(self, ctrl):
        self.ctrl = ctrl

    def actionPerformed(self, event):
        self.ctrl.insert_selected_verses()

    def disposing(self, event):
        pass


# ---------------------------------------------------------
# LOGIKA UTAMA PANEL
# ---------------------------------------------------------
class QuranLibreController:
    def __init__(self, ctx, container):
        self.ctx = ctx
        self.container = container
        self.surahs = load_quran_data()
        self.filtered_surahs = list(self.surahs)
        self.selected_surah = None
        self.populate_surah_list(self.filtered_surahs)

    def _get_surah_label(self, s, idx=None):
        num = get_surah_field(
            s, ["id", "number", "nomor", "index", "no", "surah_number", "number_of_surah"], ""
        )
        if not num and idx is not None:
            num = idx + 1
        latin = get_surah_field(
            s, ["transliteration", "name_latin", "namaLatin", "englishName", "name_en", "name"], ""
        )
        arab = get_surah_field(
            s, ["name", "nama", "arabicName", "name_arabic", "name_ar"], ""
        )
        try:
            n_int = int(num)
            if n_int in _SURAH_NAMES_ID:
                latin = _SURAH_NAMES_ID[n_int]
        except Exception:
            pass
        if latin and arab and latin != arab:
            return f"{num}. {latin} - {arab}"
        return f"{num}. {latin or arab}"

    def _label_with_num(self, s):
        idx = self.surahs.index(s) if s in self.surahs else 0
        return self._get_surah_label(s, idx)

    def populate_surah_list(self, items, select_first=True):
        cb = self.container.getControl("cbSurah")
        if not cb:
            return
        model = cb.getModel()
        labels = tuple(self._label_with_num(s) for s in items)
        model.StringItemList = labels
        if select_first and items:
            self._updating_combo = True
            try:
                cb.setText(labels[0])
            finally:
                self._updating_combo = False
            self.selected_surah = items[0]
            self.update_surah_info()

    def filter_surahs(self):
        if getattr(self, "_updating_combo", False):
            return
        cb = self.container.getControl("cbSurah")
        if not cb:
            return
        raw_text = cb.getText()
        q = raw_text.strip().lower()
        model = cb.getModel()

        def _match_rank(s, query):
            lbl = self._label_with_num(s).lower()
            # Ambil bagian nama latin saja dari label: "114. An-Nas - الناس" -> "an-nas"
            try:
                num_part, rest = lbl.split(". ", 1)
                latin_part = rest.split(" - ")[0].strip()
            except ValueError:
                num_part, latin_part = "", lbl
            if lbl == query or num_part == query or latin_part == query:
                return 0  # Prioritas 1: cocok persis (mis. "An-Nas" -> 114. An-Nas)
            if latin_part.startswith(query):
                return 1  # Prioritas 2: awalan nama surah
            if query in lbl:
                return 2  # Prioritas 3: mengandung kata kunci
            return 99

        # Jika teks sama persis dengan salah satu label surah, langsung pilih surah itu
        for s in self.surahs:
            if self._label_with_num(s).lower() == q:
                self.selected_surah = s
                self.update_surah_info()
                return

        if not q:
            self.filtered_surahs = list(self.surahs)
        else:
            ranked = [
                (_match_rank(s, q), idx, s)
                for idx, s in enumerate(self.surahs)
                if q in self._label_with_num(s).lower()
            ]
            ranked.sort(key=lambda x: (x[0], x[1]))
            self.filtered_surahs = [x[2] for x in ranked]

        # Perbarui isi dropdown tanpa menimpa teks yang sedang diketik
        self._updating_combo = True
        try:
            model.StringItemList = tuple(self._label_with_num(s) for s in self.filtered_surahs)
            cb.setText(raw_text)
        finally:
            self._updating_combo = False

        if self.filtered_surahs:
            self.selected_surah = self.filtered_surahs[0]
            self.update_surah_info()

    def on_surah_selected(self):
        cb = self.container.getControl("cbSurah")
        if not cb:
            return
        text_val = cb.getText().strip().lower()
        # 1. Cocok persis label lengkap
        for s in self.surahs:
            if self._label_with_num(s).lower() == text_val:
                self.selected_surah = s
                self.update_surah_info()
                return
        # 2. Cocok persis nama latin atau nomor
        for s in self.surahs:
            lbl = self._label_with_num(s).lower()
            try:
                num_part, rest = lbl.split(". ", 1)
                latin_part = rest.split(" - ")[0].strip()
            except ValueError:
                num_part, latin_part = "", lbl
            if text_val and (text_val == num_part or text_val == latin_part):
                self.selected_surah = s
                self.update_surah_info()
                return
        # 3. Fallback substring
        for s in self.filtered_surahs:
            if text_val and text_val in self._label_with_num(s).lower():
                self.selected_surah = s
                self.update_surah_info()
                return

    def update_surah_info(self):
        if not self.selected_surah:
            return
        verses = get_surah_verses(self.selected_surah)
        total = len(verses)
        if total == 0:
            total = int(get_surah_field(self.selected_surah, ["total_verses", "numberOfAyahs", "jumlah_ayat", "jumlahAyat", "verse_count", "ayah_count"], 0) or 0)
        lbl = self.container.getControl("lblInfo")
        if lbl:
            lbl.setText(f"Total: {total} ayat")
        tf_awal = self.container.getControl("tfAwal")
        tf_akhir = self.container.getControl("tfAkhir")
        if tf_awal:
            tf_awal.setText("1")
        if tf_akhir:
            tf_akhir.setText(str(min(1, total) if total > 0 else 1))

    def insert_selected_verses(self):
        try:
            if not self.selected_surah:
                return
            verses = get_surah_verses(self.selected_surah)
            total = len(verses)
            if total == 0:
                return

            try:
                awal = int(self.container.getControl("tfAwal").getText().strip())
            except Exception:
                awal = 1
            try:
                akhir = int(self.container.getControl("tfAkhir").getText().strip())
            except Exception:
                akhir = awal
            try:
                font_size = float(
                    self.container.getControl("tfFontSize").getText().strip()
                )
                font_size = max(6.0, min(72.0, font_size))
            except Exception:
                font_size = 18.0

            awal = max(1, min(awal, total))
            akhir = max(awal, min(akhir, total))

            use_brackets = self.container.getControl("chkBrackets").getState() == 1
            use_surah_name = self.container.getControl("chkSurahName").getState() == 1
            use_verse_num = True
            per_baris = False
            use_trans = False
            trans_per_ayat = True
            try:
                _c_vn = self.container.getControl("chkVerseNum")
                if _c_vn:
                    use_verse_num = (_c_vn.getModel().State == 1)
                _c_pb = self.container.getControl("chkPerBaris")
                if _c_pb:
                    per_baris = (_c_pb.getModel().State == 1)
                _c_tr = self.container.getControl("chkTranslation")
                if _c_tr:
                    use_trans = (_c_tr.getModel().State == 1)
                _c_opt_after = self.container.getControl("optTransAfterAll")
                if _c_opt_after and _c_opt_after.getModel().State == 1:
                    trans_per_ayat = False
            except Exception:
                pass

            surah_num_for_trans = (
                self.surahs.index(self.selected_surah) + 1
                if self.selected_surah in self.surahs
                else get_surah_field(self.selected_surah, ["id", "number", "nomor", "surah"], 1)
            )

            parts = []
            trans_parts = []
            for i in range(awal - 1, akhir):
                txt = get_verse_text(verses[i]).strip()
                num_ar = to_arabic_digits(i + 1)
                parts.append(f"{txt} {num_ar}" if use_verse_num else f"{txt}")
                if use_trans:
                    t_txt = _get_translation_id(surah_num_for_trans, i + 1).strip()
                    if t_txt:
                        trans_parts.append(f"({i + 1}) {t_txt}" if use_verse_num else t_txt)

            verses_body = "\n".join(parts) if per_baris else " ".join(parts)
            ref = ""
            if use_surah_name:
                nama_ar = get_surah_field(
                    self.selected_surah, ["name", "nama", "arabicName", "name_arabic"], ""
                )
                if awal == akhir:
                    ref = f" [{nama_ar}: {to_arabic_digits(awal)}]"
                else:
                    ref = f" [{nama_ar}: {to_arabic_digits(awal)}-{to_arabic_digits(akhir)}]"

            body = verses_body
            if use_brackets:
                body = f"\ufd3f {body} \ufd3e"
            body += ref

            desktop = self.ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", self.ctx
            )
            doc = desktop.getCurrentComponent()
            if not doc:
                return

            if doc.supportsService("com.sun.star.text.TextDocument"):
                vc = doc.getCurrentController().getViewCursor()
                text = vc.getText()
                cursor = text.createTextCursorByRange(vc)
                cursor.setPropertyValue(
                    "ParaAdjust",
                    uno.Enum("com.sun.star.style.ParagraphAdjust", "RIGHT"),
                )
                cursor.setPropertyValue(
                    "WritingMode",
                    uno.getConstantByName("com.sun.star.text.WritingMode2.RL_TB"),
                )

                def _insert_seg(seg_text, font_complex):
                    if not seg_text:
                        return
                    cursor.setPropertyValue("ParaAdjust", uno.Enum("com.sun.star.style.ParagraphAdjust", "RIGHT"))
                    cursor.setPropertyValue("WritingMode", uno.getConstantByName("com.sun.star.text.WritingMode2.RL_TB"))
                    cursor.setPropertyValue("CharFontNameComplex", font_complex)
                    cursor.setPropertyValue("CharFontName", "Traditional Arabic")
                    cursor.setPropertyValue("CharHeightComplex", font_size)
                    cursor.setPropertyValue("CharHeight", font_size)
                    text.insertString(cursor, seg_text, False)
                    cursor.collapseToEnd()

                def _insert_para_break():
                    text.insertControlCharacter(
                        cursor,
                        uno.getConstantByName("com.sun.star.text.ControlCharacter.PARAGRAPH_BREAK"),
                        False,
                    )
                    cursor.collapseToEnd()

                def _insert_trans_seg(seg_text):
                    if not seg_text:
                        return
                    t_size = max(10, int(round(font_size * 0.65)))
                    clean = seg_text.lstrip("\n")
                    _insert_para_break()
                    cursor.setPropertyValue("ParaAdjust", uno.Enum("com.sun.star.style.ParagraphAdjust", "LEFT"))
                    cursor.setPropertyValue("WritingMode", uno.getConstantByName("com.sun.star.text.WritingMode2.LR_TB"))
                    cursor.setPropertyValue("CharFontName", "Liberation Serif")
                    cursor.setPropertyValue("CharFontNameComplex", "Liberation Serif")
                    cursor.setPropertyValue("CharHeight", t_size)
                    cursor.setPropertyValue("CharHeightComplex", t_size)
                    text.insertString(cursor, clean, False)
                    cursor.collapseToEnd()

                if use_trans and trans_per_ayat and trans_parts:
                    for idx, p_txt in enumerate(parts):
                        if idx > 0:
                            _insert_para_break()
                        if use_brackets:
                            _insert_seg("\ufd3f ", "Traditional Arabic")
                        _insert_seg(p_txt, "KFGQPC HAFS Uthmanic Script")
                        if use_brackets:
                            _insert_seg(" \ufd3e", "Traditional Arabic")
                        if idx < len(trans_parts):
                            _insert_trans_seg("\n" + trans_parts[idx])
                    if ref:
                        _insert_para_break()
                        _insert_seg(ref.strip(), "Traditional Arabic")
                else:
                    if per_baris and use_brackets:
                        for idx, p_txt in enumerate(parts):
                            if idx > 0:
                                _insert_seg("\n", "Traditional Arabic")
                            _insert_seg("\ufd3f ", "Traditional Arabic")
                            _insert_seg(p_txt, "KFGQPC HAFS Uthmanic Script")
                            _insert_seg(" \ufd3e", "Traditional Arabic")
                    else:
                        if use_brackets:
                            _insert_seg("\ufd3f ", "Traditional Arabic")
                        _insert_seg(verses_body, "KFGQPC HAFS Uthmanic Script")
                        if use_brackets:
                            _insert_seg(" \ufd3e", "Traditional Arabic")
                    if ref:
                        _insert_seg(ref, "Traditional Arabic")
                    if use_trans and trans_parts:
                        _insert_trans_seg("\n" + "\n".join(trans_parts))

            elif doc.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
                sel = doc.getCurrentSelection()
                if sel and sel.supportsService("com.sun.star.sheet.SheetCell"):
                    sel.setString("")
                    sel.IsTextWrapped = True
                    sel.WritingMode = uno.getConstantByName(
                        "com.sun.star.text.WritingMode2.RL_TB"
                    )
                    sel.HoriJustify = uno.Enum("com.sun.star.table.CellHoriJustify", "RIGHT")
                    text = sel.getText()
                    cursor = text.createTextCursor()

                    def _insert_calc(seg_text, font_complex):
                        if not seg_text:
                            return
                        cursor.setPropertyValue("CharFontNameComplex", font_complex)
                        cursor.setPropertyValue("CharFontName", "Traditional Arabic")
                        cursor.setPropertyValue("CharHeightComplex", font_size)
                        cursor.setPropertyValue("CharHeight", font_size)
                        text.insertString(cursor, seg_text, False)
                        cursor.collapseToEnd()

                    def _insert_trans_calc(seg_text):
                        if not seg_text:
                            return
                        t_size = max(10, int(round(font_size * 0.65)))
                        cursor.setPropertyValue("CharFontName", "Liberation Serif")
                        cursor.setPropertyValue("CharFontNameComplex", "Liberation Serif")
                        cursor.setPropertyValue("CharHeight", t_size)
                        cursor.setPropertyValue("CharHeightComplex", t_size)
                        text.insertString(cursor, seg_text, False)
                        cursor.collapseToEnd()

                    if use_trans and trans_per_ayat and trans_parts:
                        for idx, p_txt in enumerate(parts):
                            if idx > 0:
                                _insert_calc("\n", "Traditional Arabic")
                            if use_brackets:
                                _insert_calc("\ufd3f ", "Traditional Arabic")
                            _insert_calc(p_txt, "KFGQPC HAFS Uthmanic Script")
                            if use_brackets:
                                _insert_calc(" \ufd3e", "Traditional Arabic")
                            if idx < len(trans_parts):
                                _insert_trans_calc("\n" + trans_parts[idx])
                        if ref:
                            _insert_calc("\n" + ref.strip(), "Traditional Arabic")
                    else:
                        if per_baris and use_brackets:
                            for idx, p_txt in enumerate(parts):
                                if idx > 0:
                                    _insert_calc("\n", "Traditional Arabic")
                                _insert_calc("\ufd3f ", "Traditional Arabic")
                                _insert_calc(p_txt, "KFGQPC HAFS Uthmanic Script")
                                _insert_calc(" \ufd3e", "Traditional Arabic")
                        else:
                            if use_brackets:
                                _insert_calc("\ufd3f ", "Traditional Arabic")
                            _insert_calc(verses_body, "KFGQPC HAFS Uthmanic Script")
                            if use_brackets:
                                _insert_calc(" \ufd3e", "Traditional Arabic")
                        if ref:
                            _insert_calc(ref, "Traditional Arabic")
                        if use_trans and trans_parts:
                            _insert_trans_calc("\n" + "\n".join(trans_parts))

            elif doc.supportsService("com.sun.star.presentation.PresentationDocument") or doc.supportsService("com.sun.star.drawing.DrawingDocument"):
                page = doc.getCurrentController().getCurrentPage()
                shape = doc.createInstance("com.sun.star.drawing.TextShape")
                shape.setPosition(Point(2000, 3000))
                shape.setSize(Size(22000, 4000))
                page.add(shape)
                text = shape.getText()
                cursor = text.createTextCursor()
                cursor.setPropertyValue(
                    "ParaAdjust",
                    uno.Enum("com.sun.star.style.ParagraphAdjust", "RIGHT"),
                )
                cursor.setPropertyValue(
                    "WritingMode",
                    uno.getConstantByName("com.sun.star.text.WritingMode2.RL_TB"),
                )

                def _insert_imp(seg_text, font_complex):
                    if not seg_text:
                        return
                    cursor.setPropertyValue("ParaAdjust", uno.Enum("com.sun.star.style.ParagraphAdjust", "RIGHT"))
                    cursor.setPropertyValue("WritingMode", uno.getConstantByName("com.sun.star.text.WritingMode2.RL_TB"))
                    cursor.setPropertyValue("CharFontNameComplex", font_complex)
                    cursor.setPropertyValue("CharFontName", "Traditional Arabic")
                    cursor.setPropertyValue("CharHeightComplex", font_size)
                    cursor.setPropertyValue("CharHeight", font_size)
                    text.insertString(cursor, seg_text, False)
                    cursor.collapseToEnd()

                def _insert_imp_para_break():
                    text.insertControlCharacter(
                        cursor,
                        uno.getConstantByName("com.sun.star.text.ControlCharacter.PARAGRAPH_BREAK"),
                        False,
                    )
                    cursor.collapseToEnd()

                def _insert_trans_imp(seg_text):
                    if not seg_text:
                        return
                    t_size = max(10, int(round(font_size * 0.65)))
                    clean = seg_text.lstrip("\n")
                    if clean and not clean.startswith("\u200e"):
                        clean = "\u200e" + clean
                    _insert_imp_para_break()
                    cursor.setPropertyValue("ParaAdjust", uno.Enum("com.sun.star.style.ParagraphAdjust", "LEFT"))
                    cursor.setPropertyValue("WritingMode", uno.getConstantByName("com.sun.star.text.WritingMode2.LR_TB"))
                    cursor.setPropertyValue("CharFontName", "Liberation Serif")
                    cursor.setPropertyValue("CharFontNameComplex", "Liberation Serif")
                    cursor.setPropertyValue("CharHeight", t_size)
                    cursor.setPropertyValue("CharHeightComplex", t_size)
                    text.insertString(cursor, clean, False)
                    cursor.collapseToEnd()

                if use_trans and trans_per_ayat and trans_parts:
                    for idx, p_txt in enumerate(parts):
                        if idx > 0:
                            _insert_imp_para_break()
                        if use_brackets:
                            _insert_imp("\ufd3f ", "Traditional Arabic")
                        _insert_imp(p_txt, "KFGQPC HAFS Uthmanic Script")
                        if use_brackets:
                            _insert_imp(" \ufd3e", "Traditional Arabic")
                        if idx < len(trans_parts):
                            _insert_trans_imp("\n" + trans_parts[idx])
                    if ref:
                        _insert_imp_para_break()
                        _insert_imp(ref.strip(), "Traditional Arabic")
                else:
                    if per_baris and use_brackets:
                        for idx, p_txt in enumerate(parts):
                            if idx > 0:
                                _insert_imp_para_break()
                            _insert_imp("\ufd3f ", "Traditional Arabic")
                            _insert_imp(p_txt, "KFGQPC HAFS Uthmanic Script")
                            _insert_imp(" \ufd3e", "Traditional Arabic")
                    else:
                        if use_brackets:
                            _insert_imp("\ufd3f ", "Traditional Arabic")
                        _insert_imp(verses_body, "KFGQPC HAFS Uthmanic Script")
                        if use_brackets:
                            _insert_imp(" \ufd3e", "Traditional Arabic")
                    if ref:
                        _insert_imp(ref, "Traditional Arabic")
                    if use_trans and trans_parts:
                        _insert_trans_imp("\n" + "\n".join(trans_parts))

        except Exception:
            log_error(traceback.format_exc())


# ---------------------------------------------------------
# PEMBANGUNAN UI SIDEBAR
# ---------------------------------------------------------
def _add_control(container, smgr, ctx, service, name, x, y, w, h, props):
    model = smgr.createInstanceWithContext(service, ctx)
    for k, v in props.items():
        try:
            model.setPropertyValue(k, v)
        except Exception:
            pass
    ctrl_service = service.replace("Model", "")
    ctrl = smgr.createInstanceWithContext(ctrl_service, ctx)
    ctrl.setModel(model)
    container.addControl(name, ctrl)
    ctrl.setPosSize(x, y, w, h, 15)
    try:
        ctrl.setVisible(True)
    except Exception:
        pass
    return ctrl


def build_controls_into_container(container, ctx):
    smgr = ctx.ServiceManager
    pad = 12
    W = 246
    half = (W - 12) // 2

    y = 10
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblHeader",
        pad, y, W, 28,
        {
            "Label": "  Quran Libre (Mushaf Madinah)",
            "BackgroundColor": COLOR_PRIMARY,
            "TextColor": COLOR_PRIMARY_TEXT,
            "FontName": "Segoe UI",
            "FontHeight": 10.5,
            "FontWeight": 150.0,
            "VerticalAlign": 1,
        },
    )
    y += 38

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblSurah",
        pad, y, W, 24,
        {"Label": "Pilih / Cari Surah:", "FontName": "Segoe UI", "FontHeight": 9.0, "TextColor": COLOR_TEXT},
    )
    y += 24
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlComboBoxModel", "cbSurah",
        pad, y, W, 26,
        {"Dropdown": True, "Autocomplete": True, "FontName": "Segoe UI", "FontHeight": 9.5},
    )
    y += 30
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblInfo",
        pad, y, W, 24,
        {"Label": "Total: - ayat", "FontName": "Segoe UI", "FontHeight": 8.5, "TextColor": COLOR_MUTED},
    )
    y += 22

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedLineModel", "line1",
        pad, y, W, 4, {},
    )
    y += 12

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblAwal",
        pad, y, half, 24,
        {"Label": "Ayat Awal:", "FontName": "Segoe UI", "FontHeight": 9.0, "TextColor": COLOR_TEXT},
    )
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblAkhir",
        pad + half + 12, y, half, 24,
        {"Label": "Ayat Akhir:", "FontName": "Segoe UI", "FontHeight": 9.0, "TextColor": COLOR_TEXT},
    )
    y += 24
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlEditModel", "tfAwal",
        pad, y, half, 24,
        {"Text": "1", "FontName": "Segoe UI", "FontHeight": 9.5},
    )
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlEditModel", "tfAkhir",
        pad + half + 12, y, half, 24,
        {"Text": "1", "FontName": "Segoe UI", "FontHeight": 9.5},
    )
    y += 34

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblFontSize",
        pad, y, W, 24,
        {"Label": "Ukuran Font:", "FontName": "Segoe UI", "FontHeight": 9.0, "TextColor": COLOR_TEXT},
    )
    y += 24
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlEditModel", "tfFontSize",
        pad, y, 76, 24,
        {"Text": "18", "FontName": "Segoe UI", "FontHeight": 9.5},
    )
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedTextModel", "lblPt",
        pad + 86, y + 3, 120, 24,
        {"Label": "pt (6 - 72)", "FontName": "Segoe UI", "FontHeight": 9.0, "TextColor": COLOR_MUTED},
    )
    y += 32

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlFixedLineModel", "line2",
        pad, y, W, 4, {},
    )
    y += 12

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlCheckBoxModel", "chkBrackets",
        pad, y, W, 20,
        {"Label": "Gunakan kurung ornamen ayat", "State": 1, "FontName": "Segoe UI", "FontHeight": 9.0},
    )
    y += 24
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlCheckBoxModel", "chkSurahName",
        pad, y, W, 20,
        {"Label": "Sertakan nama surah Arab", "State": 1, "FontName": "Segoe UI", "FontHeight": 9.0},
    )
    y += 34
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlCheckBoxModel", "chkVerseNum",
        pad, y, W, 20,
        {"Label": "Sertakan nomor ayat", "State": 1, "FontName": "Segoe UI", "FontHeight": 9.0},
    )
    y += 22
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlCheckBoxModel", "chkPerBaris",
        pad, y, W, 20,
        {"Label": "Tampilkan per baris", "State": 0, "FontName": "Segoe UI", "FontHeight": 9.0},
    )
    y += 22
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlCheckBoxModel", "chkTranslation",
        pad, y, W, 20,
        {"Label": "Sertakan terjemahan (ID)", "State": 0, "FontName": "Segoe UI", "FontHeight": 9.0},
    )
    y += 24
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlRadioButtonModel", "optTransPerAyat",
        pad + 14, y, W - 14, 20,
        {"Label": "Di bawah setiap ayat", "State": 1, "FontName": "Segoe UI", "FontHeight": 8.5},
    )
    y += 22
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlRadioButtonModel", "optTransAfterAll",
        pad + 14, y, W - 14, 20,
        {"Label": "Di bawah semua ayat", "State": 0, "FontName": "Segoe UI", "FontHeight": 8.5},
    )
    y += 32

    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlButtonModel", "btnInsert",
        pad, y, W, 34,
        {
            "Label": "Sisipkan Ayat",
            "BackgroundColor": COLOR_PRIMARY,
            "TextColor": COLOR_PRIMARY_TEXT,
            "FontName": "Segoe UI",
            "FontHeight": 10.0,
            "FontWeight": 150.0,
        },
    )
    y += 42
    _add_control(
        container, smgr, ctx,
        "com.sun.star.awt.UnoControlButtonModel", "btnDownloadFonts",
        pad, y, W, 28,
        {
            "Label": "Unduh Font Arab (3)",
            "BackgroundColor": 0xE2E8F0,
            "TextColor": 0x0F172A,
            "FontName": "Segoe UI",
            "FontHeight": 9.0,
            "FontWeight": 100.0,
        },
    )


def attach_listeners(container, ctrl):
    cb_surah = container.getControl("cbSurah")
    if cb_surah:
        cb_surah.addTextListener(SearchTextListener(ctrl))
        cb_surah.addItemListener(SurahItemListener(ctrl))
    btn = container.getControl("btnInsert")
    if btn:
        btn.addActionListener(InsertActionListener(ctrl))
    btn_dl = container.getControl("btnDownloadFonts")
    if btn_dl:
        btn_dl.addActionListener(DownloadFontsActionListener(ctrl))


# ---------------------------------------------------------
# KELAS SIDEBAR PANEL & FACTORY
# ---------------------------------------------------------
class QuranLibrePanel(unohelper.Base, XUIElement, XToolPanel, XSidebarPanel, XComponent):
    def __init__(self, ctx, parent_window, resource_url):
        self.ctx = ctx
        self.resource_url = resource_url
        smgr = ctx.ServiceManager

        self.container = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlContainer", ctx
        )
        cmodel = smgr.createInstanceWithContext(
            "com.sun.star.awt.UnoControlContainerModel", ctx
        )
        cmodel.setPropertyValue("BackgroundColor", COLOR_BG)
        self.container.setModel(cmodel)

        toolkit = smgr.createInstanceWithContext("com.sun.star.awt.Toolkit", ctx)
        self.container.createPeer(toolkit, parent_window)
        self.container.setVisible(True)

        ps = parent_window.getPosSize()
        init_w = max(260, ps.Width)
        init_h = max(400, ps.Height)
        self.container.setPosSize(0, 0, init_w, init_h, 15)
        log_error(f"Panel __init__: parent={ps.Width}x{ps.Height} init={init_w}x{init_h} peer={self.container.getPeer() is not None}")

        build_controls_into_container(self.container, ctx)
        self.ctrl = QuranLibreController(ctx, self.container)
        attach_listeners(self.container, self.ctrl)

        self.resize_listener = ResizeListener(self.container)
        self.container.addWindowListener(self.resize_listener)
        try:
            parent_window.addWindowListener(self.resize_listener)
        except Exception:
            pass
        relayout_controls(self.container, init_w)

    def getRealInterface(self):
        return self

    @property
    def Frame(self):
        return None

    @property
    def ResourceURL(self):
        return self.resource_url

    @property
    def Type(self):
        return uno.getConstantByName("com.sun.star.ui.UIElementType.TOOLPANEL")

    def createAccessible(self, parent):
        return None

    @property
    def Window(self):
        return self.container.getPeer()

    def getHeightForWidth(self, width):
        try:
            w = max(220, int(width))
            self.container.setPosSize(0, 0, w, 550, 15)
            self.container.setVisible(True)
            relayout_controls(self.container, w)
        except Exception:
            log_error(traceback.format_exc())
        return LayoutSize(550, 550, 550)

    def getMinimalWidth(self):
        return 220

    def dispose(self):
        try:
            if self.container:
                self.container.dispose()
        except Exception:
            pass

    def addEventListener(self, listener):
        pass

    def removeEventListener(self, listener):
        pass


class QuranLibrePanelFactory(unohelper.Base, XUIElementFactory, XServiceInfo):
    IMPLEMENTATION_NAME = "com.quranlibre.SidebarFactory"
    SERVICE_NAMES = ("com.sun.star.ui.UIElementFactory",)

    def __init__(self, ctx):
        self.ctx = ctx

    def createUIElement(self, resource_url, args):
        try:
            log_error(f"createUIElement: {resource_url} | args={[a.Name for a in args]}")
            if resource_url == "private:resource/toolpanel/QuranLibre/MainPanel":
                parent = None
                for p in args:
                    if p.Name == "ParentWindow":
                        parent = p.Value
                        break
                if parent:
                    return QuranLibrePanel(self.ctx, parent, resource_url)
        except Exception:
            log_error(traceback.format_exc())
        return None

    def getImplementationName(self):
        return self.IMPLEMENTATION_NAME

    def supportsService(self, name):
        return name in self.SERVICE_NAMES

    def getSupportedServiceNames(self):
        return self.SERVICE_NAMES


# ---------------------------------------------------------
# DISPATCHER MENU BAR (MEMBUKA SIDEBAR)
# ---------------------------------------------------------
class QuranLibreDispatch(unohelper.Base, XDispatch):
    def __init__(self, ctx, frame):
        self.ctx = ctx
        self.frame = frame

    def dispatch(self, url, args):
        try:
            smgr = self.ctx.ServiceManager
            dispatcher = smgr.createInstanceWithContext(
                "com.sun.star.frame.DispatchHelper", self.ctx
            )
            dispatcher.executeDispatch(
                self.frame,
                ".uno:Sidebar",
                "",
                0,
                (create_prop("Visible", True),),
            )
            dispatcher.executeDispatch(
                self.frame,
                ".uno:SidebarDeck.QuranLibreDeck",
                "",
                0,
                (),
            )
        except Exception:
            log_error(traceback.format_exc())

    def addStatusListener(self, control, url):
        pass

    def removeStatusListener(self, control, url):
        pass


class QuranLibreProtocolHandler(unohelper.Base, XDispatchProvider, XServiceInfo):
    IMPLEMENTATION_NAME = "com.quranlibre.extension.ProtocolHandler"
    SERVICE_NAMES = ("com.sun.star.frame.ProtocolHandler",)

    def __init__(self, ctx):
        self.ctx = ctx
        self.frame = None

    def initialize(self, args):
        if args:
            self.frame = args[0]

    def queryDispatch(self, url, target, flags):
        if url.Protocol == "com.quranlibre.extension:":
            return QuranLibreDispatch(self.ctx, self.frame)
        return None

    def queryDispatches(self, requests):
        return tuple(
            self.queryDispatch(r.FeatureURL, r.FrameName, r.SearchFlags)
            for r in requests
        )

    def getImplementationName(self):
        return self.IMPLEMENTATION_NAME

    def supportsService(self, name):
        return name in self.SERVICE_NAMES

    def getSupportedServiceNames(self):
        return self.SERVICE_NAMES


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(
    QuranLibrePanelFactory,
    QuranLibrePanelFactory.IMPLEMENTATION_NAME,
    QuranLibrePanelFactory.SERVICE_NAMES,
)
g_ImplementationHelper.addImplementation(
    QuranLibreProtocolHandler,
    QuranLibreProtocolHandler.IMPLEMENTATION_NAME,
    QuranLibreProtocolHandler.SERVICE_NAMES,
)

def _on_download_fonts(btn=None):
    import time
    fonts = [
        ("KFGQPC HAFS Uthmanic Script.ttf", "https://raw.githubusercontent.com/N45hrY4qub/Quran-Libre/main/fonts/KFGQPC%20HAFS%20Uthmanic%20Script.ttf"),
        ("Traditional Arabic.ttf", "https://raw.githubusercontent.com/N45hrY4qub/Quran-Libre/main/fonts/Traditional%20Arabic.ttf"),
        ("Traditional Arabic Bold.ttf", "https://raw.githubusercontent.com/N45hrY4qub/Quran-Libre/main/fonts/Traditional%20Arabic%20Bold.ttf"),
    ]
    total = len(fonts)
    dl_dir = os.path.join(os.path.expanduser("~"), "Downloads", "QuranLibre-Fonts")
    os.makedirs(dl_dir, exist_ok=True)

    def _set_btn(label, enabled=True):
        if btn is not None:
            try:
                model = btn.getModel()
                model.Label = label
                btn.setEnable(enabled)
            except Exception:
                pass

    try:
        _set_btn(f"Mengunduh 0/{total}...", False)
        for i, (fname, url) in enumerate(fonts, start=1):
            dest = os.path.join(dl_dir, fname)
            if not os.path.exists(dest):
                urllib.request.urlretrieve(url, dest)
            _set_btn(f"Mengunduh {i}/{total}...", False)

        try:
            os.startfile(dl_dir)
        except Exception:
            pass

        _set_btn("Selesai! (Folder Dibuka)", True)
        time.sleep(3)
        _set_btn(f"Unduh Font Arab ({total})", True)
    except Exception:
        _set_btn("Gagal! Coba Lagi", True)
