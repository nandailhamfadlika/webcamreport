# Pengambilan Gambar Webcam Berkala & Unggah ke Google Drive (Python)

Program pemantauan berbasis Python untuk mata kuliah **Pemrograman Internet of Things (IoT) - Pekan 14**. Program ini mengakuisisi gambar dari perangkat webcam secara otomatis setiap **5 menit (300 detik)** menggunakan OpenCV dan mengunggahnya secara langsung ke folder tujuan di **Google Drive** melalui Google Drive API v3.

## Identitas Mahasiswa

- **Nama Lengkap**: Nanda Ilham Fadlika
- **NIM**: 0110223051
- **Program Studi**: Teknik Informatika
- **Mata Kuliah**: Pemrograman IoT (Kelas Rabu - 2026/1)

## Fitur Utama

- **Akuisisi Berkala Presisi**: Menjalankan siklus pengambilan gambar setiap 300 detik (5 menit) dengan kompensasi durasi eksekusi serta pelepasan perangkat kamera (`cap.release()`) di antara siklus agar kamera tidak terkunci terus-menerus.
- **Pemanasan Sensor Kamera (Warm-up Frames)**: Membaca beberapa frame awal sebelum menyimpan citra akhir agar pencahayaan otomatis (*auto-exposure* dan *white balance*) webcam stabil.
- **Stempel Waktu (Watermark Overlay)**: Menyematkan informasi tanggal, waktu pengambilan, serta identitas perangkat pada sudut kiri bawah citra JPEG.
- **Integrasi Google Drive API v3**: Mendukung autentikasi OAuth 2.0 (`credentials.json` & pembaruan otomatis `token.json`) maupun Service Account, pembuatan folder tujuan otomatis (`IoT_Webcam_Captures`), serta mekanisme percobaan ulang (*retry*) saat jaringan tidak stabil.

## Struktur Berkas

```text
webcamreport/
├── webcam_gdrive_uploader.py   # Skrip utama pengambilan gambar & unggah Google Drive
├── requirements.txt            # Daftar pustaka Python yang dibutuhkan
├── .env.example                # Contoh konfigurasi variabel lingkungan
├── .gitignore                  # Pengecualian berkas kredensial & tangkapan lokal
└── README.md                   # Dokumentasi proyek
```

## Prasyarat & Instalasi

1. Pastikan **Python 3.10+** telah terpasang.
2. Kloning repositori ini dan masuk ke direktori proyek:
   ```bash
   git clone https://github.com/nandailhamfadlika/webcamreport.git
   cd webcamreport
   ```
3. Buat *virtual environment* dan pasang seluruh dependensi:
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .\.venv\Scripts\Activate.ps1
   # Linux / macOS
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

## Konfigurasi Google Drive API

1. Buka [Google Cloud Console](https://console.cloud.google.com/) dan buat proyek baru atau pilih proyek yang tersedia.
2. Aktifkan layanan **Google Drive API** pada menu **APIs & Services > Library**.
3. Konfigurasikan **OAuth Consent Screen** (pilih *External* dan tambahkan alamat email Google Anda pada daftar *Test Users*).
4. Masuk ke menu **APIs & Services > Credentials**, klik **Create Credentials > OAuth client ID**, lalu pilih tipe aplikasi **Desktop app**.
5. Unduh berkas JSON kredensial tersebut, ubah namanya menjadi `credentials.json`, dan letakkan di direktori utama proyek ini.

## Cara Menjalankan Program

### 1. Menjalankan Pemantauan Berkala (Setiap 5 Menit)

```bash
python webcam_gdrive_uploader.py
```

Pada eksekusi pertama, jendela peramban akan terbuka untuk meminta izin akses Google Drive. Setelah disetujui, berkas `token.json` akan disimpan secara otomatis untuk siklus berikutnya.

### 2. Opsi Argumen Baris Perintah (CLI)

```bash
# Uji coba 1 kali pengambilan gambar dan langsung unggah ke Google Drive
python webcam_gdrive_uploader.py --max-captures 1

# Mengubah interval menjadi 60 detik dan menghapus berkas lokal setelah terunggah
python webcam_gdrive_uploader.py --interval 60 --delete-local

# Uji coba fungsi webcam secara lokal tanpa mengunggah ke Google Drive
python webcam_gdrive_uploader.py --skip-upload --max-captures 1
```

| Argumen | Nilai Bawaan | Keterangan |
| :--- | :--- | :--- |
| `--interval` | `300` | Jeda waktu antar pengambilan gambar dalam satuan detik (300 detik = 5 menit) |
| `--camera` | `0` | Indeks perangkat kamera pada sistem operasi |
| `--output-dir` | `captures` | Folder penyimpanan sementara berkas JPEG di komputer lokal |
| `--folder-name` | `IoT_Webcam_Captures` | Nama folder tujuan penyimpanan di Google Drive |
| `--folder-id` | *(kosong)* | ID folder spesifik di Google Drive (opsional) |
| `--max-captures` | `0` | Jumlah maksimum siklus pengambilan (`0` berarti berjalan tanpa batas) |
| `--delete-local` | `False` | Menghapus berkas JPEG lokal segera setelah berhasil diunggah |
| `--no-watermark` | `False` | Menonaktifkan teks stempel waktu pada gambar |
| `--skip-upload` | `False` | Mengambil gambar ke folder lokal saja tanpa mengunggah ke Google Drive |
