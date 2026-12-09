# VocalSense AI — Smart Vocal Analytics & Training Platform

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/elowgelo/VocalSense)
[![Tests](https://img.shields.io/badge/tests-33%2F33%20passed-success.svg)](https://github.com/elowgelo/VocalSense)
[![Architecture](https://img.shields.io/badge/architecture-FastAPI%20%2B%20Vue%203-blue.svg)](https://github.com/elowgelo/VocalSense)
[![DSP Engine](https://img.shields.io/badge/DSP-YIN%20v2.4%20%7C%20Librosa-orange.svg)](https://github.com/elowgelo/VocalSense)
[![Compliance](https://img.shields.io/badge/SRS%20%26%20SDD-Verified-purple.svg)](https://github.com/elowgelo/VocalSense)

Platform latihan vokal cerdas berbasis kecerdasan buatan dan pemrosesan sinyal digital (*Digital Signal Processing* / DSP) presisi tinggi untuk evaluasi nada bernyanyi, resonansi vokal, stabilitas nada, dan vibrato secara komprehensif sesuai spesifikasi SRS (*Software Requirements Specification*) dan SDD (*Software Design Description*).

---

## Daftar Isi
- [Fitur Utama](#fitur-utama)
- [Arsitektur Sistem](#arsitektur-sistem)
- [Teknologi yang Digunakan](#teknologi-yang-digunakan)
- [Struktur Repositori](#struktur-repositori)
- [Panduan Memulai](#panduan-memulai)
  - [Opsi 1: Menjalankan dengan Docker Compose (Produksi)](#opsi-1-menjalankan-dengan-docker-compose-produksi)
  - [Opsi 2: Menjalankan secara Lokal (Pengembangan)](#opsi-2-menjalankan-secara-lokal-pengembangan)
- [Pengujian Otomatis (Test Suite)](#pengujian-otomatis-test-suite)
- [Akun Administrator](#akun-administrator)
- [Lisensi](#lisensi)

---

## Fitur Utama

### 1. Chromatic Tuner Presisi Tinggi
- Pendeteksian nada dasar (*fundamental frequency* / $F_0$) secara real-time dengan deviasi cents (-50 hingga +50 cents).
- Dilengkapi *noise gate threshold slider* untuk mengabaikan kebisingan latar belakang dan *confidence filter*.

### 2. Interactive Vocal Range Finder
- Pengujian rentang vokal nada terendah (*Lowest Note*) hingga tertinggi (*Highest Note*) pada tuts piano interaktif 88-tuts.
- Klasifikasi tipe suara otomatis (Soprano, Mezzo-Soprano, Contralto, Tenor, Baritone, Bass) yang tersimpan langsung ke profil vokal pengguna di basis data.

### 3. DAW-Style Singing Studio & Piano Roll
- Studio bernyanyi interaktif dengan jendela geser visualisasi pitch track real-time.
- Panduan melodi Do-Re-Mi dan arpeggio latihan dengan audio synth piano bawaan.
- Perekam vokal berbasis Web Audio API MediaRecorder dengan visualisasi waveform live.
- **Audio Trimmer Interaktif**: Pemotongan audio awal/akhir dengan slider presisi, tombol play/pause segmen terpilih, dan pengiriman segmen terpilih langsung ke mesin evaluasi.
- **Validasi Unggah Audio Ketat**: Validasi biner *magic bytes* (RIFF/WAVE, ID3/MP3, OGG, FLAC) dan penolakan berkas non-audio.

### 4. Mesin DSP Server-Side Sejati (Real DSP Engine)
- **Ekstraksi Pitch YIN v2.4**: Menggunakan korelasi silang FFT (*Fast Autocorrelation*) dengan ambang batas komparasi absolut dan interpolasi parabolik.
- **Analisis Resonansi 3-Pita (Welch PSD)**: Menghitung pembagian energi akustik nyata antara *Chest Voice* (100–300 Hz), *Mask/Mixed Voice* (300–1000 Hz), dan *Head Voice* (1000–3000 Hz).
- **Deteksi Vibrato**: Mengukur kecepatan vibrato nyata (rentang alami 5–7 Hz) dan kedalaman vibrato (*extent* dalam cents).
- **Stabilitas Nada & Cents Deviation**: Menghitung ketepatan nada vokal terhadap frekuensi target standar A4=440Hz.

### 5. Komparasi Vokal (Audio Take Comparison)
- Membandingkan dua rekaman vokal berbeda menggunakan algoritma *Dynamic Time Warping* (DTW) pada trajektori pitch.
- Menghasilkan metrik *Pitch Similarity*, *Tempo & Rhythm Alignment*, serta *Stability Delta*.

### 6. AI Vocal Coach Terintegrasi
- Rekomendasi vokal cerdas yang didasarkan langsung pada metrik akustik objektif hasil ekstraksi DSP (tanpa fabrikasi data/halusinasi).
- Dukungan model Google Gemini API dengan fallback algoritma heuristik deterministik adaptif.

### 7. Rapor Bernyanyi Interaktif & Ekspor PDF
- Visualisasi radar chart 5 dimensi performa bernyanyi: Akurasi Nada, Jangkauan Vokal, Keseimbangan Resonansi, Kontrol Vibrato, dan Dinamika/Napas.
- Lembar rapor siap cetak atau simpan ke format PDF menggunakan stylesheet `@media print` yang rapi.

### 8. Manajemen Akun, RBAC, dan Billing Freemium
- Autentikasi JWT dengan masa kedaluwarsa ketat dan sistem *token blacklisting* saat logout.
- *Role-Based Access Control* (RBAC) membedakan hak akses `SUPERADMIN` dan `SINGER`.
- Penegakan batas kuota rekaman berdasarkan tier akun sesuai SRS:
  - **Free**: Maksimal 60 detik per take, 5 drill harian.
  - **Pro**: Maksimal 300 detik (5 menit) per take, latihan tak terbatas (Rp 79.000 / bulan).
  - **Premium**: Maksimal 900 detik (15 menit) per take, fitur studio lengkap & AI Coach prioritas (Rp 149.000 / bulan).
- Integrasi pembayaran QRIS Midtrans dengan payload berstandar industri EMVCo TLV panjang dinamis.

### 9. Superadmin Telemetry & System Configuration
- Dashboard telemetri administrator dengan visualisasi energi spektral FFT 24-band live dan pemantauan latensi DSP.
- Penghitungan metrik pengguna aktif 30 hari secara transparan tanpa manipulasi data.
- Pengaturan batas toleransi nada (*cents tolerance*) dan kuota tier secara dinamis.

---

## Arsitektur Sistem

```
┌────────────────────────────────────────────────────────┐
│             Peramban Web Klien (Browser)               │
│  - Vue 3 Single Page Application (Vite + Tailwind CSS) │
│  - Web Audio API (Live Analyser, MediaRecorder)        │
│  - Canvas Piano Roll + Chart.js Radar Visualization    │
└───────────────────────────┬────────────────────────────┘
                            │ REST API (JSON / Multipart Audio)
                            ▼
┌────────────────────────────────────────────────────────┐
│             Layanan Backend (FastAPI Core)             │
│  - Router: Auth, Vocal, Admin, Billing                 │
│  - Security: JWT HS256, Password Bcrypt, RBAC Guard    │
│  - Rate Limiting: SlowAPI (Anti-DDoS / Brute-Force)    │
└───────────────────────────┬────────────────────────────┘
                            │ Audio Signal Buffer (NumPy / SciPy)
                            ▼
┌────────────────────────────────────────────────────────┐
│               Mesin Akustik & DSP Server               │
│  - YIN v2.4 Pitch Extraction (Fast Autocorrelation)    │
│  - Librosa Spectral Analysis & Welch PSD Resonansi     │
│  - Real Vibrato Frequency & Extent Extraction          │
│  - Dynamic Time Warping (DTW) Vocal Take Comparison    │
└────────────────────────────────────────────────────────┘
```

---

## Teknologi yang Digunakan

| Komponen | Teknologi | Keterangan |
|---|---|---|
| **Frontend Framework** | Vue 3 (Composition API) + Vite | Antarmuka pengguna modern, cepat, dan reaktif |
| **CSS & Komponen UI** | Tailwind CSS + Lucide Icons | Desain antarmuka Studio Pro bertaraf profesional |
| **State & Routing** | Pinia + Vue Router 4 | Manajemen state terpusat dan navigasi SPA |
| **Backend Framework** | FastAPI + Uvicorn | Server backend asinkron berkinerja tinggi |
| **Pemrosesan DSP** | NumPy, SciPy, Librosa, SoundFile | Analisis sinyal digital dan ekstraksi fitur akustik |
| **Basis Data** | SQLite3 / PostgreSQL 16 | Penyimpanan relasional terstruktur dengan SQLAlchemy ORM |
| **Keamanan & Auth** | PyJWT, Passlib (Bcrypt), SlowAPI | Autentikasi terenkripsi, RBAC, dan pembatasan laju |
| **Gateway Pembayaran** | Midtrans QRIS (EMVCo TLV Format) | Sistem penagihan langganan otomatis |
| **Kontainerisasi** | Docker + Docker Compose + Nginx | Pengemasan dan orkestrasi kontainer produksi |

---

## Struktur Repositori

```text
VocalSense/
├── app/                        # Aplikasi Frontend (Vue 3 SPA)
│   ├── src/
│   │   ├── api/                # Klien HTTP Axios terpusat
│   │   ├── components/         # Komponen UI (Navbar, AudioTrimmer, Modal)
│   │   ├── router/             # Konfigurasi rute Vue Router & Auth Guards
│   │   ├── stores/             # Pinia Stores (auth, vocal, admin)
│   │   ├── utils/              # Pitch detection, audio recorder, MIDI helper
│   │   └── views/              # Halaman: Home, Studio, Tuner, RangeFinder,
│   │                           # Analytics, Report, Billing, Admin, Auth
│   ├── package.json            # Dependensi Node.js
│   └── vite.config.js          # Konfigurasi build Vite & dev proxy
├── backend/                    # Layanan Backend API & DSP Engine
│   ├── routers/                # Sub-router: auth, vocal, admin, billing
│   ├── config.py               # Konfigurasi sistem & batas kuota tier
│   ├── database.py             # Koneksi engine database SQLAlchemy
│   ├── dsp_engine.py           # Mesin DSP server: YIN v2.4, Librosa, Welch PSD
│   ├── main.py                 # Titik masuk FastAPI & middleware
│   ├── models.py               # Definisi model tabel ORM
│   ├── schemas.py              # Skema validasi Pydantic V2
│   ├── security.py             # Hashing password, JWT token, blacklist, RBAC
│   ├── seed.py                 # Inisialisasi basis data & akun Superadmin
│   ├── test_*.py               # Rangkaian pengujian otomatis (33 unit tests)
│   └── requirements.txt        # Dependensi Python
├── docs/                       # Dokumentasi Rekayasa Perangkat Lunak
│   ├── SRS_11241075.docx.pdf   # Software Requirements Specification
│   └── SDD_VocalSense_AI.docx.pdf # Software Design Description
├── legacy_prototype/           # Arsip prototipe awal statis (HTML/CSS/JS)
├── docker-compose.yml          # Konfigurasi orkestrasi kontainer multi-service
├── DEPLOYMENT.md               # Panduan deployment dan operasi produksi
└── README.md                   # Berkas dokumentasi utama proyek
```

---

## Panduan Memulai

### Opsi 1: Menjalankan dengan Docker Compose (Produksi)

Jalankan seluruh layanan (Frontend Nginx + Backend FastAPI + Volume Persisten) hanya dengan satu perintah:

```bash
# 1. Salin template konfigurasi lingkungan
cp .env.example .env

# 2. Bangun citra dan jalankan kontainer
docker compose up --build -d

# 3. Akses antarmuka aplikasi melalui peramban
# Buka http://localhost
```

Untuk melihat panduan lengkap deployment kontainer, silakan baca [DEPLOYMENT.md](file:///D:/Kuliah/IPPL/DEPLOYMENT.md).

---

### Opsi 2: Menjalankan secara Lokal (Pengembangan)

#### 1. Persiapan Backend:
```bash
cd backend

# Buat virtual environment Python (v3.11+)
python -m venv venv

# Aktifkan virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Instal seluruh dependensi
pip install -r requirements.txt

# Jalankan server FastAPI
uvicorn main:app --reload --port 8000
```
Backend akan aktif di `http://localhost:8000`. Dokumentasi interaktif Swagger UI dapat diakses di `http://localhost:8000/docs`.

#### 2. Persiapan Frontend:
```bash
cd app

# Instal dependensi Node.js
npm install

# Jalankan server pengembangan Vite
npm run dev
```
Frontend akan aktif di `http://localhost:5173`.

---

## Pengujian Otomatis (Test Suite)

Seluruh 33 uji otomatis telah diverifikasi lulus 100%:

```bash
cd backend
pytest -v
```

### Rincian Modul Pengujian:
- `test_dsp_engine.py` (6 passed): Algoritma YIN v2.4, Librosa centroid, rasio 3-pita resonansi, vibrato 5-7 Hz, validasi magic bytes, dan sinyal senyap.
- `test_auth_security.py` (8 passed): Validasi password kompleks, token expiration & blacklist, RBAC Superadmin vs Singer, kuota durasi tier, dan keamanan injeksi.
- `test_vocal_tools_and_ai_coach.py` (6 passed): Persistensi rentang vokal, komparasi audio DTW & tempo match, serta grounding rekomendasi AI Coach terhadap data DSP.
- `test_billing_admin_docker.py` (5 passed): Format EMVCo QRIS TLV, pembatalan langganan & audit log, metrik FFT admin jujur, dan integritas volume Docker.
- `test_backend.py` (8 passed): Pengujian alur end-to-end terintegrasi registrasi, profil vokal, unggah rekaman, audit telemetri, dan webhook Midtrans SHA-512.

### Membangun Frontend:
```bash
cd app
npm run build
```
Hasil build teroptimasi siap produksi tanpa kesalahan sintaksis atau *bundling warning*.

---

## Akun Administrator

Akun `SUPERADMIN` dibuat otomatis saat inisialisasi jika variabel lingkungan `SUPERADMIN_EMAIL` dan `SUPERADMIN_PASSWORD` disetel pada `.env` atau *environment variables* server (pada `ENVIRONMENT=production`, pembuatan akun bawaan dilewati apabila kedua variabel tersebut tidak disetel).

> Pengguna umum dapat membuat akun sendiri melalui menu Registrasi (`/register`) dengan tier akun bawaan `Free`.

---

## Lisensi & Hak Cipta

Proyek ini dikembangkan untuk keperluan akademik mata kuliah **Implementasi Perancangan Perangkat Lunak (IPPL)**, Program Studi Informatika, Institut Teknologi Kalimantan (ITK).
