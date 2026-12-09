
# AgriDash

### Agricultural Analytics & Food Security Intelligence Platform

![Version](https://img.shields.io/badge/Version-0.1.0-2e7d32)
![Python](https://img.shields.io/badge/Python-3.11-3776ab)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Status](https://img.shields.io/badge/Status-Active_Development-15803d)

**AgriDash** (`AgriDash-0.1`) merupakan platform analitik pertanian dan ketahanan pangan berbasis data untuk Kabupaten Kediri. Sistem ini mengintegrasikan analisis produksi komoditas, informasi harga pangan, prakiraan cuaca, pemodelan machine learning, serta sistem peringatan dini agroklimat.

AgriDash dikembangkan sebagai bagian dari program hilirisasi **SINERGI** untuk mendukung pengambilan keputusan berbasis data pada sektor pertanian dan ketahanan pangan.

Platform ini dirancang untuk membantu pemangku kepentingan, termasuk Dinas Ketahanan Pangan dan Pertanian Kabupaten Kediri, dalam memahami kondisi wilayah, mengidentifikasi pola produksi, dan memperoleh informasi strategis secara terpadu.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Machine Learning & Analytics](#machine-learning--analytics)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Data Sources](#data-sources)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Team](#team)

---

## Overview

AgriDash menyediakan pendekatan analitik terintegrasi melalui beberapa komponen utama:

- Analisis produksi pertanian berdasarkan wilayah dan sektor komoditas.
- Penyajian informasi harga pangan tingkat konsumen.
- Integrasi prakiraan cuaca dan evaluasi risiko agroklimat.
- Analisis pola wilayah menggunakan machine learning.
- Prakiraan produksi berbasis time series.
- Penyajian hasil analisis melalui dashboard interaktif.

Sistem mencakup tiga sektor komoditas utama:

| Sektor | Fokus Analisis |
|---|---|
| Tanaman Pangan | Produksi, luas panen, dan produktivitas |
| Hortikultura | Distribusi dan karakteristik produksi komoditas |
| Biofarmaka | Analisis produksi dan potensi wilayah |

---

## Key Features

### 1. Executive Dashboard

Menyajikan ringkasan indikator utama pertanian dan ketahanan pangan Kabupaten Kediri, termasuk informasi produksi, tren komoditas, kondisi cuaca, serta insight analitik.

### 2. Regional Agricultural Analytics

Menyediakan analisis distribusi produksi, luas panen, dan produktivitas komoditas berdasarkan wilayah kecamatan.

### 3. Food Price Information

Mengintegrasikan data harga pangan tingkat konsumen secara langsung dari **Siskaperbapo Jawa Timur** untuk wilayah Kabupaten Kediri.

Data harga mencakup pemantauan dari:

- Pasar Pamenang
- Pasar Gringging
- Pasar Ngadiluwih

Fitur ini mendukung perbandingan harga antarperiode, penyaringan kategori komoditas, dan visualisasi perubahan harga.

Pengambilan data dilakukan melalui sumber Siskaperbapo tanpa memerlukan API key berbayar dari Bapanas atau API Indonesia.

### 4. Weather & Agroclimate Information

Terintegrasi dengan layanan prakiraan cuaca publik BMKG untuk memperoleh informasi cuaca berdasarkan wilayah desa/kelurahan.

Informasi cuaca digunakan untuk mendukung evaluasi kondisi agroklimat, termasuk:

- Curah hujan
- Suhu udara
- Kelembapan udara
- Prakiraan cuaca berkala

### 5. Early Warning System

Menyajikan informasi risiko cuaca pertanian berdasarkan parameter prakiraan BMKG.

Sistem membantu pengguna memahami potensi kondisi cuaca yang perlu diperhatikan dalam aktivitas pertanian.

### 6. Machine Learning Analytics

Menyediakan analisis berbasis machine learning untuk sektor Tanaman Pangan, Hortikultura, dan Biofarmaka.

Metode yang digunakan meliputi:

- K-Means Clustering
- Principal Component Analysis (PCA)
- Exponential Smoothing (ETS) Forecasting

Hasil analisis disajikan dalam bentuk visualisasi, ringkasan evaluasi, dan file hasil pemodelan.

### 7. Data Center & Reporting

Menyediakan akses terpusat terhadap dataset dan hasil analisis, termasuk:

- Dataset sektoral
- Hasil clustering
- Hasil PCA
- Hasil forecasting
- File CSV siap unduh
- Pelaporan hasil analitik

### 8. Authentication & Access Control

Sistem menggunakan autentikasi berbasis JWT dan pengaturan akses berdasarkan peran.

Role yang tersedia:

| Role | Access |
|---|---|
| `super_admin` | Akses administratif dan pengelolaan data |
| `viewer` | Akses untuk melihat informasi dan hasil analisis |

### 9. Audit Trail

Mencatat aktivitas pengguna yang relevan untuk mendukung transparansi, pelacakan aktivitas, dan pengelolaan sistem.

### 10. Data Caching

Menggunakan mekanisme cache dengan **Time-to-Live (TTL) 600 detik** untuk membantu mengurangi permintaan berulang terhadap sumber data eksternal.

---

## Machine Learning & Analytics

AgriDash mengintegrasikan beberapa pendekatan analitik untuk mendukung eksplorasi dan pemahaman data pertanian.

| Method | Purpose |
|---|---|
| K-Means Clustering | Mengelompokkan wilayah berdasarkan karakteristik indikator pertanian |
| PCA | Mereduksi dimensi data dan membantu eksplorasi pola multivariat |
| ETS Forecasting | Menghasilkan proyeksi data deret waktu berdasarkan pola historis |

### Model Artifacts

Sistem memanfaatkan artefak pemodelan yang telah disiapkan, seperti:

- Serialized model bundle (`.pkl`)
- Dataset hasil preprocessing
- Hasil analisis dalam format CSV
- File prediksi dan evaluasi model

Artefak tersebut digunakan oleh backend untuk menyajikan hasil analitik kepada frontend.

---

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Data Visualization | Chart.js |
| Database | PostgreSQL / Supabase |
| ORM | SQLAlchemy |
| Authentication | OAuth2, JWT |
| Password Security | Passlib / Bcrypt |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Time Series | Statsmodels |
| HTTP Client | Requests |
| Caching | In-memory TTL Cache |
| Testing | Pytest, FastAPI TestClient |

---

## System Architecture

AgriDash menggunakan arsitektur berbasis FastAPI yang mengintegrasikan backend API dan frontend web dalam satu server aplikasi.

```text
+--------------------------------------------------+
|                   Data Sources                   |
|                                                  |
|  BPS / DKPP       Siskaperbapo Jatim            |
|  BMKG             Local CSV & Model Bundles      |
+-------------------------+------------------------+
                          |
                          v
+--------------------------------------------------+
|                Data Processing                   |
|                                                  |
|  Data Preparation | Preprocessing | ML Models    |
|  K-Means          | PCA            | ETS          |
+-------------------------+------------------------+
                          |
                          v
+--------------------------------------------------+
|                 FastAPI Backend                  |
|                                                  |
|  REST API | Authentication | RBAC               |
|  Audit Trail | Cache | Data & Model Services     |
+-------------------------+------------------------+
                          |
                          v
+--------------------------------------------------+
|                  Frontend                        |
|                                                  |
|  app/index.html | app/script.js | app/style.css  |
|                                                  |
|  Dashboard | Charts | Data Center | Reporting    |
+--------------------------------------------------+
```

---

## Project Structure

```text
AgriDash-0.1/
├── api/                 # FastAPI application and API modules
├── app/                 # Frontend application
│   ├── index.html       # Main dashboard interface
│   ├── script.js        # Frontend logic
│   └── style.css        # UI styling
├── data/                # Raw, cleaned, and model-ready datasets
├── docs/                # Technical documentation
├── lib/                 # Shared utilities and helpers
├── models/              # Serialized model bundles and parameters
├── notebooks/            # EDA and modeling experiments
├── output/               # Modeling outputs and evaluation results
├── outputs/              # Analytical reports and summaries
├── public/                # Static assets
├── src/                   # ETL, preprocessing, and ML pipelines
├── tests/                 # Unit and integration tests
├── requirements.txt       # Python dependencies
└── README.md              # Project documentation
```

---

## Data Sources

| Data | Source |
|---|---|
| Agricultural production | BPS and DKPP Kabupaten Kediri |
| Food prices | Siskaperbapo Provinsi Jawa Timur |
| Weather forecasts | BMKG |
| Modeling datasets | Prepared local datasets and CSV outputs |

### External Data Integration

**Siskaperbapo Jawa Timur**

Website: https://siskaperbapo.jatimprov.go.id/

Used for consumer-level food price information in Kabupaten Kediri.

**BMKG**

Website: https://api.bmkg.go.id/

Used for public weather forecast information.

---

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/zarahrnw/AgriDash-0.1.git
cd AgriDash-0.1
```

### 2. Create Virtual Environment

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

---

## Configuration

Create a `.env` file in the project directory if the application requires environment-based configuration.

Example:

```env
DATABASE_URL=postgresql://user:password@host:port/database
SECRET_KEY=replace_with_a_secure_random_secret
ALGORITHM=HS256
AGRIDASH_ENVIRONMENT=development
```

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string for other application integrations |
| `AGRIDASH_AUTH_DATABASE_URL` | Dedicated PostgreSQL connection string for auth persistence |
| `SECRET_KEY` | Secret key used for JWT signing |
| `ALGORITHM` | JWT signing algorithm |
| `AGRIDASH_ENVIRONMENT` | Application environment |
| `AGRIDASH_AUTH_DATABASE_URL` | Persistent PostgreSQL URL for Vercel auth users and audit records |

Configuration requirements may depend on the active backend implementation.

**Security Notes**

- Never commit real credentials or secrets to GitHub.
- Keep `.env` excluded through `.gitignore`.
- Use a strong secret key for JWT authentication.
- Do not expose database credentials in frontend code.

### Vercel authentication storage

Vercel's function filesystem is not persistent. Configure `AGRIDASH_AUTH_DATABASE_URL`
in the Vercel project settings with a PostgreSQL connection string from a provider such
as Neon. Set it for every deployment environment. The application uses local JSON files
only outside Vercel when no database URL is configured.

Before deploying the version that removes the local auth files from Git, migrate them
once from a trusted local checkout:

```powershell
$env:AGRIDASH_AUTH_DATABASE_URL = "your-postgresql-connection-string"
python -m api.migrate_auth_storage
```

The migration preserves all account fields and password hashes, imports every audit
entry, skips identical rows if rerun, and stops without overwriting conflicting rows.
Keep the local auth files until migration completes and the database contents are
verified. Then set the same database URL in Vercel, redeploy, and test login using an
existing account.

---

## Running the Application

Start the FastAPI server from the project root:

```bash
uvicorn api.main:app --reload
```

Once the server is running, access the application through:

| Service | URL |
|---|---|
| AgriDash Web Application | http://127.0.0.1:8000/app/index.html |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |

The frontend is served directly by FastAPI. A separate frontend development server is not required for the standard local application workflow.

---

## API Documentation

FastAPI automatically provides interactive API documentation.

- Swagger UI: `/docs`
- ReDoc: `/redoc`

The available endpoints depend on the API modules registered in the current backend implementation.

---

## Testing

Run the automated test suite from the project root:

```bash
python -m pytest -v
```

Testing may include API behavior, data processing, authentication, and application service validation.

---

## Team

| Role | Contributor | Responsibility |
|---|---|---|
| Data Engineer | Zarah | Data preparation, ETL, and dataset management |
| ML Engineer | Zerlina | Clustering, PCA, and ETS forecasting |
| Backend / API Developer | Linda | FastAPI, API integration, authentication, and backend services |
| Frontend / UI Developer | Dhini | Dashboard interface, visualization, and user experience |

---

## Project Information

AgriDash is developed as an agricultural analytics platform for Kabupaten Kediri under the **SINERGI** downstreaming program.

The project aims to support data-driven agricultural planning through integrated information, statistical analysis, machine learning, and interactive visualization.

---

<p align="center">
  <b>AgriDash — Turning Agricultural Data into Strategic Insights</b>
</p>
