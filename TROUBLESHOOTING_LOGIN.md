# Troubleshooting Login AgriDash

## Routing Vercel

Set **Root Directory** pada Vercel ke direktori repository yang berisi
`pyproject.toml` dan `vercel.json`. Gunakan FastAPI framework preset; konfigurasi
repository menetapkan entrypoint `api.main:app`, sehingga seluruh path termasuk
`/api/v1/*`, `/health`, `/docs`, dan `/openapi.json` ditangani aplikasi yang sama.
Frontend dan asetnya disajikan dari direktori `app` pada domain yang sama.

## Login gagal di Vercel

Login menggunakan data yang dibaca backend. `users.json` dan `audit_trail.jsonl`
tidak dapat dipakai sebagai penyimpanan Vercel karena filesystem function bersifat
sementara dan perubahan file tidak dibagikan secara konsisten ke instance lain.
Jika database belum dikonfigurasi atau data lama belum dimigrasikan, akun lama tidak
akan ditemukan atau hash lama tidak akan tersedia.

1. Pastikan `AGRIDASH_AUTH_DATABASE_URL` telah diatur pada Vercel untuk environment
   deployment yang aktif.
2. Jalankan migrasi satu kali dari checkout tepercaya yang masih memiliki file auth:
   `python -m api.migrate_auth_storage`.
3. Pastikan migrasi selesai tanpa konflik sebelum membuat deployment baru.
4. Coba login dengan kredensial yang sudah ada. Migrasi mempertahankan password hash
   sehingga tidak memerlukan reset password.

Jangan masukkan kredensial database ke kode frontend, commit, atau log. Jangan menghapus
salinan lokal file auth sebelum migrasi selesai dan data database diverifikasi.

## Menjalankan lokal

Tanpa `AGRIDASH_AUTH_DATABASE_URL` atau `DATABASE_URL`, backend lokal memakai file auth
di `api/auth`. Buka aplikasi melalui backend Uvicorn, bukan lewat URL `file://`:

```powershell
uvicorn api.main:app --reload
```

Kemudian buka `http://127.0.0.1:8000/app/login.html`.

## Memeriksa error

- `401 Username atau password salah`: backend berhasil dijangkau, tetapi akun/password
  yang diperiksa tidak cocok dengan penyimpanan yang sedang digunakan. Jangan reset
  kredensial. Verifikasi penyimpanan dan status migrasi.
- Error konfigurasi persistent storage di Vercel: set `AGRIDASH_AUTH_DATABASE_URL`,
  jalankan migrasi, lalu redeploy.
- Error koneksi database: verifikasi URL dan akses jaringan database melalui pengaturan
  environment Vercel. Jangan menyalin connection string ke log atau issue publik.
