# Portofolio / CV Dinamis

Website portofolio dengan **halaman publik** untuk menampilkan profil dan **dasbor admin** untuk mengelola isinya.
Dibuat untuk UTS Pemrograman Web.

## Fitur

- Halaman publik: profil, skill, pengalaman kerja, proyek, riwayat pendidikan, dan formulir kontak.
- Dasbor admin (wajib login): ubah profil + foto, **CRUD** skill, pengalaman, proyek, pendidikan, serta baca/hapus pesan masuk.
- Validasi di server: field wajib, panjang maksimal, rentang angka, format email/URL/bulan, dan urutan tanggal.
- Keamanan dasar: password di-hash, token CSRF pada semua form POST, query SQL berparameter, upload foto dibatasi tipe dan ukuran.
- Tampilan responsif (mobile dan desktop) bertema hitam-merah, dibangun dengan Bootstrap 5 dan CSS kustom. Perlu koneksi internet agar Bootstrap (CDN) termuat.

## Teknologi

| Sisi | Teknologi |
|------|-----------|
| Backend | Python 3, Flask |
| Database | SQLite (bawaan Python, tanpa instalasi tambahan) |
| Frontend | Bootstrap 5 (CDN), HTML, CSS, JavaScript (Jinja2 template) |
| Deploy | Gunicorn (`Procfile` sudah disediakan) |

## Struktur folder

```
portfolio/
├── run.py              # file untuk menjalankan aplikasi
├── run.bat / run.sh    # jalankan otomatis (Windows / macOS-Linux)
├── app.py              # rute, validasi, dan CRUD
├── db.py               # koneksi dan skema database
├── requirements.txt
├── Procfile            # perintah start untuk hosting
├── templates/          # halaman publik + templates/admin/ (dasbor)
└── static/             # css, js, dan uploads/ (foto profil)
```

## Menjalankan secara lokal

**Cara cepat:** Windows klik dua kali `run.bat`; macOS/Linux jalankan `./run.sh`; atau buka `run.py` di VS Code lalu klik Run. Cara manual ada di bawah.

1. Pastikan Python 3.10+ terpasang.
2. Buka terminal di folder proyek, lalu buat virtual environment:
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```
3. Pasang dependensi:
   ```bash
   pip install -r requirements.txt
   ```
4. (Opsional) Atur akun admin dan secret key lewat environment variable. Contoh nilainya ada di `.env.example`.
   Bila dilewati, akun bawaan adalah **username `admin`**, **password `admin123`**.
5. Jalankan aplikasi:
   ```bash
   python run.py
   ```
6. Buka `http://127.0.0.1:5000`. Dasbor ada di `http://127.0.0.1:5000/admin` (atau klik tombol **Admin**).

Database `instance/portfolio.db` dibuat otomatis beserta data contoh saat pertama kali dijalankan.
Untuk mengatur ulang data, hapus file tersebut lalu jalankan ulang.

## Cara deploy (contoh: Render)

1. Unggah proyek ke repositori GitHub (publik).
2. Di Render, buat **Web Service** dari repositori tersebut.
3. Isi pengaturan:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
4. Tambahkan environment variable `SECRET_KEY`, `ADMIN_USERNAME`, dan `ADMIN_PASSWORD`.
5. Catatan: di paket gratis, penyimpanan disk bersifat sementara sehingga data SQLite dan foto bisa hilang saat
   layanan restart. Untuk data tetap, pasang Persistent Disk lalu arahkan `DATABASE_PATH` ke disk tersebut,
   atau gunakan PythonAnywhere yang menyimpan file secara permanen.

## Rute utama

| Rute | Fungsi |
|------|--------|
| `/` | Halaman publik portofolio |
| `/login`, `/logout` | Masuk dan keluar admin |
| `/admin` | Ringkasan dasbor |
| `/admin/profil` | Ubah profil dan foto |
| `/admin/<skills\|experiences\|projects\|education>` | Daftar (Read) |
| `/admin/<bagian>/tambah` | Tambah (Create) |
| `/admin/<bagian>/<id>/ubah` | Ubah (Update) |
| `/admin/<bagian>/<id>/hapus` | Hapus (Delete, POST) |
| `/admin/pesan` | Pesan dari formulir kontak |

## Identitas

Isi bagian ini dengan nama, NIM, dan kelas Anda.
