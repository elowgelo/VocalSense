# Panduan Deployment Produksi — VocalSense AI

Dokumen ini menjelaskan prosedur instalasi, konfigurasi lingkungan, inisialisasi basis data, orkestrasi kontainer (Docker & Docker Compose), dan verifikasi kesehatan sistem **VocalSense AI** sesuai spesifikasi SRS dan SDD.

---

## 1. Topologi Arsitektur Sistem

Sistem dirancang dengan arsitektur decoupled antara antarmuka pengguna (Frontend SPA) dan mesin pemrosesan audio (FastAPI Backend + DSP Engine):

```
[ Klien / Peramban Web (AudioContext / WebAudio) ]
                        │
                        ▼ (Port 80 / 443)
┌──────────────────────────────────────────────────────────────────┐
│ Layanan Frontend (Nginx 1.27-Alpine + Vue 3 Vite SPA)           │
│ - Reverse Proxy `/api/` -> `http://backend:8000`                │
│ - Gzip Compression & Cache Header Aset Statis                   │
│ - Header Keamanan: CSP, X-Frame-Options: DENY, X-Content-Type   │
└────────────────┬─────────────────────────────────────────────────┘
                 │ (Internal Docker Network `vocalsense-net`)
                 ▼
┌──────────────────────────────────────────────────────────────────┐
│ Layanan Backend (FastAPI + Uvicorn Workers)                     │
│ - Mesin DSP Nyata: YIN v2.4, Librosa Spectral Centroid &        │
│   Energy, Welch PSD 3-Band Resonance, Vibrato (5-7 Hz)          │
│ - Penegakan Kuota & RBAC Otoritatif (SUPERADMIN / SINGER)       │
│ - Validasi Magic Bytes Audio (RIFF/WAVE, ID3/MP3, OGG, FLAC)     │
│ - AI Coach Berbasis DSP Metrik Nyata (Gemini REST / Heuristik)  │
│ - Billing Midtrans QRIS Standar EMVCo TLV Dynamic Length        │
└──────────────┬───────────────────────────────────┬───────────────┘
               │                                   │
               ▼                                   ▼
┌──────────────────────────────┐   ┌──────────────────────────────┐
│ Basis Data Relasional        │   │ Media Storage Persisten      │
│ - SQLite3 / PostgreSQL 16    │   │ - Volume `uploads_data`      │
│ - Terpasang di `/app/vocalsense.db`│ - Terpasang di `/app/uploads` │
└──────────────────────────────┘   └──────────────────────────────┘
```

---

## 2. Prasyarat Sistem

- **Docker Engine**: Versi 24.0+ atau Docker Desktop terbaru.
- **Docker Compose**: Versi 2.20+.
- **Node.js** (untuk pengembangan lokal tanpa Docker): v20.x+.
- **Python** (untuk pengembangan lokal tanpa Docker): v3.11 s/d v3.14.

---

## 3. Konfigurasi Lingkungan (`.env`)

Salin berkas template lingkungan ke root proyek atau direktori `backend/`:

```bash
cp .env.example .env
```

Sesuaikan parameter rahasia pada `.env`:
- `SECRET_KEY`: String acak aman minimal 32 karakter (dapat digenerate dengan `python -c "import secrets; print(secrets.token_hex(32))"`).
- `ALLOWED_ORIGINS`: Daftar origin peramban yang diizinkan (contoh: `http://localhost,http://localhost:80,http://localhost:5173`).
- `MIDTRANS_SERVER_KEY`: Kunci otentikasi Midtrans Payment Gateway.
- `GEMINI_API_KEY`: Kunci API Google Gemini untuk AI Vocal Coach (opsional; fallback heuristik deterministik aktif otomatis jika tidak disetel).
- `ENVIRONMENT`: Setel ke `production` untuk deployment live.

---

## 4. Peluncuran Produksi Menggunakan Docker Compose

Jalankan orkestrasi kontainer dengan build otomatis:

```bash
# 1. Build citra kontainer dan jalankan di latar belakang
docker compose up --build -d

# 2. Pantau status kesehatan kontainer
docker compose ps

# 3. Pantau log real-time
docker compose logs -f
```

### Port Layanan Terbuka:
- **Frontend SPA & Reverse Proxy**: `http://localhost:80`
- **FastAPI Core API**: `http://localhost:8000` (dapat diakses internal via proxy atau langsung)

---

## 5. Inisialisasi & Akun Administrator

Skema basis data dan akun administrator utama diinisialisasi secara otomatis saat aplikasi backend pertama kali dimulai via `seed.py` apabila `SUPERADMIN_EMAIL` dan `SUPERADMIN_PASSWORD` disetel di *environment variables* (pada `ENVIRONMENT=production`, sistem akan melewati pembuatan akun admin jika keduanya tidak disetel).

> [!NOTE]
> Sistem sengaja **tidak melakukan seeding data dummy/palsu** untuk pengguna penyanyi. Pengguna baru dapat mendaftar langsung melalui antarmuka registrasi (`/register`) dengan penegakan password kuat (minimal 8 karakter, huruf besar, huruf kecil, angka, dan simbol).

Untuk mengeksekusi seed ulang secara manual:
```bash
docker compose exec backend python seed.py
```

---

## 6. Verifikasi Endpoint Kesehatan (Health Check)

Jalankan uji kesehatan untuk memastikan seluruh subsistem aktif:

```bash
# 1. Uji endpoint kesehatan backend
curl -f http://localhost:8000/api/health
# Respons yang diharapkan: {"status": "ok"}

# 2. Uji endpoint reverse proxy Nginx
curl -f http://localhost/health
# Respons yang diharapkan: {"status": "ok"}

# 3. Uji status kontainer Docker
docker inspect --format='{{json .State.Health.Status}}' vocalsense-backend
# Output: "healthy"
```

---

## 7. Eksekusi Test Suite Otomatis

Seluruh 33 pengujian unit, integrasi, dan keamanan telah diverifikasi lulus 100%:

### Menjalankan Seluruh Pengujian Backend (`pytest`):
```bash
# Di dalam kontainer Docker:
docker compose exec backend pytest -v

# Atau di virtual environment lokal (Windows PowerShell):
cd backend
.\venv\Scripts\pytest -v

# Atau di Linux/macOS:
cd backend
./venv/bin/pytest -v
```

### Rincian Modul Pengujian:
1. `test_dsp_engine.py` (6 tests): Validasi algoritma YIN v2.4, Librosa spectral centroid, rasio energi 3-band, deteksi vibrato (5-7 Hz), validasi magic bytes audio, dan penanganan sinyal senyap.
2. `test_auth_security.py` (8 tests): Validasi kompleksitas password, enkripsi bcrypt, token expiration & blacklisting, RBAC Superadmin vs Singer, pembatasan kuota durasi tier (60s vs 300s), dan mitigasi injeksi.
3. `test_vocal_tools_and_ai_coach.py` (6 tests): Validasi persistensi profil jangkauan vokal, perbandingan rekaman audio (pitch DTW & tempo match), serta grounding rekomendasi AI Coach terhadap metrik DSP nyata tanpa halusinasi.
4. `test_billing_admin_docker.py` (5 tests): Validasi format payload QRIS EMVCo TLV, pembatalan langganan & audit log, metrik telemetri admin FFT nyata tanpa manipulasi angka, dan integritas volume Docker (`/app/uploads`).
5. `test_backend.py` (8 tests): Pengujian integrasi alur end-to-end lengkap dari registrasi, profil vokal, unggah rekaman, audit telemetri, dan webhook Midtrans SHA-512.

### Membangun Frontend Production:
```bash
cd app
npm run build
```
*(Menghasilkan bundle statis teroptimasi di `app/dist/` tanpa kesalahan).*

---

## 8. Menjalankan Pengembangan Lokal (Tanpa Docker)

### Backend:
```bash
cd backend
# Buat dan aktifkan virtual environment
python -m venv venv
.\venv\Scripts\activate   # Windows
# source venv/bin/activate # Linux/macOS

# Instal dependensi
pip install -r requirements.txt

# Jalankan server
uvicorn main:app --reload --port 8000
```

### Frontend:
```bash
cd app
npm install
npm run dev
```
Akses antarmuka di `http://localhost:5173`.

---

## 9. Pemecahan Masalah (Troubleshooting)

1. **Port 80 Terpakai**:
   Ubah pemetaan port pada `docker-compose.yml` dari `"80:80"` menjadi `"8080:80"`.
2. **Audio Upload Ditolak (HTTP 400)**:
   Pastikan berkas audio berformat WAV/MP3/OGG/FLAC valid. Backend memvalidasi *magic bytes* berkas biner secara ketat, bukan sekadar memeriksa ekstensi nama berkas.
3. **Pembatasan Kuota Rekaman (HTTP 403)**:
   Akun Free memiliki batas durasi maksimal 60 detik per take dan 5 drill harian sesuai spesifikasi SRS. Untuk durasi lebih panjang, tingkatkan tier pengguna menjadi Pro (300 detik) atau Premium (900 detik) via menu Billing atau Superadmin Console.
