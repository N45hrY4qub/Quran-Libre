# Quran Libre (Mushaf Madinah)

**Quran Libre** adalah ekstensi LibreOffice berbasis **Sidebar modern** untuk menyisipkan ayat Al-Qur'an (Rasm Utsmani / Mushaf Madinah) secara cepat, rapi, dan tepat ke dalam dokumen **LibreOffice Writer**, **Calc**, maupun **Impress**.

---

## Fitur Utama

* **Panel Sidebar Terintegrasi** — Tampilan modern bernuansa hijau zamrud (`#0F6B4E`) yang menempel rapi di sisi kanan LibreOffice tanpa mengganggu area kerja.
* **Akses Cepat Satu Klik** — Klik menu **`Al-Qur'an`** pada menubar untuk langsung membuka panel Sidebar.
* **Pencarian & Pemilihan Surah Mudah** — Filter surah berdasarkan nomor, nama Latin, maupun nama Arab, dilengkapi indikator jumlah total ayat secara otomatis.
* **Rentang Ayat Fleksibel** — Sisipkan satu ayat atau beberapa ayat sekaligus dengan pembatasan otomatis sesuai jumlah ayat pada surah terpilih.
* **Kustomisasi Tampilan Ayat** — Atur ukuran font (6–72 pt), opsi penambahan kurung ornamen ayat (`﴿ ... ﴾`), serta opsi penyertaan nama surah dan nomor ayat dalam huruf Arab.
* **Dukungan Multi-Aplikasi** — Berfungsi di **Writer** (format RTL & perataan kanan otomatis), **Calc** (format teks terbungkus & RTL dalam sel), dan **Impress** (otomatis membuat *Text Box* rata kanan).
* **Pembaruan Otomatis (*Auto-Update*)** — Terhubung langsung dengan GitHub Releases melalui `update.xml` sehingga pengguna dapat memperbarui ekstensi langsung dari *Extension Manager* LibreOffice.

---

## Cara Instalasi

1. Unduh file **`QuranLibre.oxt`** versi terbaru dari halaman [Releases](https://github.com/N45hrY4qub/Quran-Libre/releases/latest).
2. Buka **LibreOffice**.
3. Masuk ke menu **Tools → Extension Manager...**.
4. Klik tombol **Add...**, lalu pilih file **`QuranLibre.oxt`** yang telah diunduh.
5. Tutup seluruh jendela LibreOffice dan buka kembali.

---

## Cara Penggunaan

1. Klik menu **`Al-Qur'an`** di menubar atas (atau klik ikon **Mushaf Hijau Zamrud** pada bilah Sidebar di sebelah kanan).
2. Cari dan pilih surah yang diinginkan pada kolom **Cari Surah** / **Pilih Surah**.
3. Tentukan **Ayat Awal**, **Ayat Akhir**, serta **Ukuran Font**.
4. Centang atau hapus centang opsi **Kurung ornamen ayat** dan **Sertakan nama surah Arab** sesuai kebutuhan.
5. Arahkan kursor pada dokumen Anda, lalu klik tombol **Sisipkan Ayat**.

> **Catatan Font:** Untuk tampilan Rasm Utsmani terbaik, pastikan font **`KFGQPC HAFS Uthmanic Script`** dan **`Traditional Arabic`** sudah terpasang di sistem Anda.

---

## Memperbarui Ekstensi

Untuk memeriksa dan memasang pembaruan terbaru:
1. Buka **Tools → Extension Manager...** di LibreOffice.
2. Klik tombol **Check for Updates**.
3. Jika versi baru tersedia, ikuti petunjuk di layar untuk memasangnya secara otomatis.

---

## Struktur Repositori

```text
Quran-Libre/
├── QuranLibreExt/       # Kode sumber ekstensi (main.py, Sidebar.xcu, Addons.xcu, description.xml, icon.png, quran.json)
├── QuranLibre.oxt       # Paket ekstensi LibreOffice siap pasang
├── update.xml           # Konfigurasi auto-update untuk LibreOffice Extension Manager
└── README.md            # Dokumentasi proyek

Lisensi & Kontribusi
Proyek ini dikembangkan untuk memudahkan penulisan dan penyisipan ayat suci Al-Qur'an di LibreOffice. Masukan, laporan kendala, maupun saran fitur baru sangat diterima melalui halaman Issues.

## Sumber Data

- **Teks Ayat Al-Qur'an (Mushaf Madinah):** Menggunakan standar rasm Utsmani dengan font **`KFGQPC HAFS Uthmanic Script`** / **`Traditional Arabic`**.
- **Terjemahan Bahasa Indonesia:** Bersumber dari dataset **`indonesian_affairs.json`** (Terjemahan Kementerian Agama Republik Indonesia / Kemenag RI).
- **Teks Ayat Al-Qur'an (Mushaf Madinah):** diambil dari **`https://github.com/risan/quran-json`**.

## Pengembangan & Teknologi

Ekstensi **Quran Libre** ini dikembangkan dengan bantuan **AI (Gemini)** untuk:
- Perancangan dan implementasi skrip Python berbasis LibreOffice UNO API (`Writer`, `Calc`, dan `Impress`).
- Penanganan arah penulisan teks campuran (**RTL** untuk Arab dan **LTR** untuk terjemahan) menggunakan pemisahan `PARAGRAPH_BREAK` serta pengaman Unicode LRM (`\u200e`).
- Perapian antarmuka *sidebar*, pengemasan arsip `.oxt`, serta konfigurasi mekanisme *auto-update* (`update.xml`) melalui GitHub Releases.