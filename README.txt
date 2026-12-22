PAKET EMASKU HARIAN — GITHUB PAGES + AUTO-UPDATE (GITHUB ACTIONS)
=================================================================

Isi folder:
- index.html                        : Aplikasi & widget harga emas (otomatis membaca prices.json)
- prices.json                       : File data harga harian yang diperbarui otomatis
- manifest.json                     : Konfigurasi PWA (instal ke layar utama HP)
- sw.js                             : Service worker (network-first untuk prices.json)
- icon-192.png & icon-512.png       : Ikon layar utama
- scripts/update_prices.py          : Skrip Python pembaru harga harian
- .github/workflows/update-prices.yml : Jadwal otomatis GitHub Actions (tiap 09.00 WIB)

LANGKAH SETUP DI GITHUB (SEKALI SAJA)
1. Ekstrak file emasku-github-auto.zip.
2. Buat repositori baru (Public) di https://github.com (contoh: emasku-harian).
3. Unggah SEMUA file dan folder hasil ekstrak (termasuk folder tersembunyi .github dan scripts) ke repositori.
   *Catatan: Jika lewat browser web GitHub folder .github tidak ikut ter-drag, buat file baru langsung di GitHub dengan nama:
   .github/workflows/update-prices.yml
   lalu salin isinya dari file tersebut.*
4. Aktifkan izin tulis untuk GitHub Actions:
   - Buka tab "Settings" -> "Actions" -> "General"
   - Di bagian "Workflow permissions", pilih "Read and write permissions", lalu klik "Save".
5. Aktifkan GitHub Pages:
   - Buka tab "Settings" -> "Pages"
   - Di bagian "Branch", pilih "main" dan folder "/ (root)", lalu klik "Save".
6. Tes jalankan otomatis pertama kali:
   - Buka tab "Actions" -> pilih "Update Harga Emas Harian" -> klik "Run workflow".
   - Jika harga baru berhasil diambil, file prices.json akan otomatis diperbarui dan aplikasi ikut berubah!

CARA PASANG KE HOME SCREEN HP
- Android (Chrome): Buka tautan GitHub Pages Anda -> ketuk titik tiga -> "Tambahkan ke layar utama".
- iPhone (Safari): Buka tautan GitHub Pages Anda -> ketuk tombol Bagikan -> "Tambah ke Layar Utama".

Catatan penting:
Skrip update_prices.py mengambil kurs USD/IDR dari API publik gratis (open.er-api.com) dan mencoba membaca harga emas dari hargaemas.com. Jika suatu saat struktur halaman sumber berubah atau memblokir akses bot, skrip akan aman melewati pembaruan tanpa merusak data prices.json yang sudah ada.
