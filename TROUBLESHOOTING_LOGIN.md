# Troubleshooting Login AgriDash (`401 Unauthorized`)

Pesan **"Username atau password salah"** (`401 Unauthorized` pada `POST /api/v1/auth/login`) terjadi ketika kredensial tidak cocok dengan data di backend atau halaman login diakses langsung lewat protokol `file://` (`file:///D:/AgriDash-0.1/app/login.html`) alih-alih melalui server Uvicorn (`http://127.0.0.1:8000`).

---

## 1. Buka Aplikasi Lewat Server Backend

1. **Akses URL Server:** Pastikan `uvicorn` berjalan di `http://127.0.0.1:8000`, lalu buka `http://127.0.0.1:8000/app/login.html` (atau `http://127.0.0.1:8000/` jika sudah diarahkan ke login).
   - *Verifikasi:* Address bar memakai `http://127.0.0.1:8000/...` dan form login tampil normal.
2. **Bersihkan Storage Browser:** Buka **DevTools** (`F12` / `Ctrl + Shift + I`) → tab **Application / Storage** → hapus `localStorage` dan `sessionStorage` untuk `127.0.0.1:8000`, lalu *refresh*.
   - *Verifikasi:* `localStorage` dan `sessionStorage` kosong sebelum mencoba masuk.
3. **Login Ulang:** Ketik kredensial secara manual tanpa spasi berlebih (`superadmin` / `super123` atau `user` / `user123`).
   - *Verifikasi:* Login mengarah ke dashboard (`200 OK`); jika masih gagal, lanjut ke bagian backend.

---

## 2. Penyebab `401 Unauthorized` di Backend (`api/auth`)

- **Password tersimpan dalam bentuk hash atau berbeda dari password awal:** Password di database/storage bisa berupa hash (`bcrypt`/SHA) atau hanya dipakai saat *seeding* awal.
- **Akun belum di-seed atau payload tidak sesuai:** Data `superadmin` / `user` belum tersedia di penyimpanan/database, atau field pada payload `login.js` tidak cocok dengan schema di `api/schemas`.
- **Password akun sudah pernah diubah:** Kredensial awal tidak lagi sama dengan data aktif.

---

## 3. Cek & Reset Kredensial di Kode Backend

1. **Periksa logika autentikasi:** Cek `api/auth`, `api/routers`, dan `api/services` untuk melihat cara verifikasi password dan pencocokan user.
2. **Periksa proses seed user:** Pastikan inisialisasi/seed data membuat akun `superadmin` dan `user` dengan password yang sesuai.
3. **Reset atau sesuaikan kredensial:** Perbarui data user/hash atau data seed, simpan file, lalu biarkan `uvicorn --reload` memuat ulang perubahan.
4. **Cek respons API:** Ulangi login sambil memantau tab **Network** di browser dan pastikan respons `POST /api/v1/auth/login` berstatus `200 OK`.