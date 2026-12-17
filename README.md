# 📧 send_email.py — Otomasi Kirim Email Massal via SMTP

Skrip Python untuk mengirim email massal melalui server SMTP apa pun
(host & port diatur di file `.env`), dengan **pengujian nyata pada
server Zimbra**. Dirancang untuk keperluan seperti
undangan atau pengumuman acara (mis. ICSEEBA 2027), dengan perlindungan
anti-spam dan lampiran file.

> **Syarat:** Python 3.10+ · Tanpa dependensi eksternal (hanya standard library) ·
> Tidak perlu `pip install` apa pun.

---

## ✅ Kompatibilitas & Status Testing

| Provider | Status |
|---|---|
| **Zimbra** (server yang dipakai pengembang) | ✅ **Sudah diuji nyata — login, kirim, lampiran OK** |
| Provider SMTP lain (Gmail, Outlook, mail server sendiri, dll.) | 🚧 **Menyusul** — kode SMTP standar (STARTTLS/SSL), tapi belum diuji |

Host & port SMTP diatur di file `.env` (lihat [`.env.example`](.env.example)):

```env
SMTP_HOST='smtp.example.com'   # host SMTP provider Anda (WAJIB)
SMTP_PORT_STARTTLS='587'       # port STARTTLS (default 587)
SMTP_PORT_SSL='465'            # port SSL langsung (default 465)
```

> ℹ️ Kontribusi pengujian provider lain sangat welcome!

---

## 🌐 Contoh Konfigurasi SMTP Provider

Isi `SMTP_HOST` (dan port bila berbeda dari default) di file `.env` sesuai
provider Anda. Beberapa contoh yang umum diketahui:

| Provider | `SMTP_HOST` | Port | Catatan |
|---|---|---|---|
| **Zimbra — surel.brin.go.id** ✅ | `surel.brin.go.id` | 587 / 465 | **Sudah diuji** — akun `@brin.go.id` (lihat panduan di bawah) |
| Gmail | `smtp.gmail.com` | 587 / 465 | Jika 2FA aktif, pakai **App Password** (bukan password biasa) |
| Outlook / Office 365 | `smtp.office365.com` | 587 | Port 465 tidak didukung — pakai STARTTLS |
| Yahoo Mail | `smtp.mail.yahoo.com` | 587 / 465 | Butuh **App Password** |
| iCloud Mail | `smtp.mail.me.com` | 587 | Butuh **App Password** di appleid.apple.com |
| Zoho Mail | `smtp.zoho.com` | 587 / 465 | Region tertentu: `smtp.zoho.com.au`, `smtp.zoho.eu` |
| QQ Mail (Tiongkok) | `smtp.qq.com` | 587 / 465 | Butuh **Authorization Code** |
| Yandex | `smtp.yandex.ru` | 587 / 465 | Butuh **App Password** |
| SendGrid | `smtp.sendgrid.net` | 587 | Password = **API key** SendGrid |
| Mailgun | `smtp.mailgun.org` | 587 | Password = SMTP password di dashboard |
| Amazon SES | `email-smtp.<region>.amazonaws.com` | 587 | Contoh: `email-smtp.ap-southeast-1.amazonaws.com` |
| Hosting cPanel / domain sendiri | `mail.domainanda.com` | 465 / 587 | Default cPanel; username = alamat email lengkap |

> ⚠️ Port & kebijakan provider bisa berubah sewaktu-waktu — selalu cek
> dokumentasi resmi provider Anda. Mulai dengan **dry-run**, lalu kirim
> 1 email percobaan ke alamat sendiri sebelum massal.

### 🔎 Panduan khusus: surel.brin.go.id (Zimbra BRIN)

Untuk akun webmail BRIN (`*@brin.go.id`), langkah-langkahnya:

1. **Pastikan akun aktif** — buka <https://surel.brin.go.id/> dan login
   dulu menggunakan akun Anda (format: `nama@brin.go.id` + password webmail).
   Jika belum bisa login di browser, script juga tidak akan bisa.
2. **Isi file `.env`** dengan konfigurasi berikut:

   ```env
   EMAIL_USERNAME='nama_anda@brin.go.id'
   EMAIL_PASSWORD='password_webmail_anda'
   SMTP_HOST='surel.brin.go.id'
   SMTP_PORT_STARTTLS='587'
   SMTP_PORT_SSL='465'
   ```

3. **Uji koneksi** tanpa mengirim apa pun:

   ```bash
   python3 send_email.py --csv recipients_contoh.csv --content email_contoh.txt \
          --subject "Tes" --dry-run
   ```

   Pastikan muncul `SMTP server : surel.brin.go.id:587` dan
   `Login sebagai: nama_anda@brin.go.id`.
4. **Kirim 1 email percobaan** ke alamat email Anda sendiri (bukan massal
   dulu) untuk memastikan sampai ke inbox, bukan folder spam.
5. Setelah itu, jalankan pengiriman massal sungguhan.

---

## ✨ Fitur

| Fitur | Keterangan |
|---|---|
| 📄 CSV penerima | Kolom wajib `email`; opsional `name` & `subject` (header boleh `to`, `alamat`, dll.) |
| 📝 Isi email | File `.txt` (plain text) atau `.html` (HTML — dikirim multipart: teks + HTML) |
| 📎 Lampiran | PDF, DOCX, XLSX, gambar, dll. — MIME type deteksi otomatis, boleh lebih dari satu, mendukung glob |
| 🎯 Personalisasi | Placeholder `{name}` dan `{email}` di subject & body |
| 🛡️ Anti-spam | Jeda acak **4–5 detik** per penerima, skip email invalid/duplikat, retry terbatas |
| 🔐 Keamanan kredensial | Login dibaca dari file **`.env`** — **tidak ada password di dalam script** (aman dibagikan) |
| 👀 Dry-run | `--dry-run` untuk pratinjau tanpa mengirim email |
| 🔄 Koneksi | Otomatis STARTTLS (587) → fallback SSL (465) |

---

## 📁 Struktur Folder

```
.
├── send_email.py          # Script utama
├── .env                   # Kredensial login (JANGAN dibagikan — sudah di-.gitignore)
├── .env.example           # Template kredensial (format .env) untuk dibagikan
├── .gitignore             # Mencegah .env ikut ter-commit
├── LICENSE                # Lisensi MIT
├── README.md              # Dokumen ini
├── recipients_contoh.csv  # Contoh format CSV penerima
├── email_contoh.html      # Contoh isi email HTML
├── email_contoh.txt       # Contoh isi email plain text
└── GB-...-OMAN.pdf        # Contoh file lampiran
```

---

## 🚀 Panduan Penggunaan

### Langkah 1 — Siapkan file `.env` (sekali saja)

Script **tidak menyimpan password di dalam kode** — kredensial dibaca dari
file `.env`, formatnya didokumentasikan di [`.env.example`](.env.example):

```bash
cp .env.example .env
```

Kemudian **edit `.env`** dan isi dengan akun webmail Anda:

```env
EMAIL_USERNAME='akun_anda@example.com'
EMAIL_PASSWORD='password_anda'
SMTP_HOST='smtp.example.com'
```

**Aturan format file `.env`:**

| Aturan | Keterangan |
|---|---|
| Format baris | `KEY='nilai'` — tanda kutip `'` atau `"` bersifat opsional |
| Komentar | Baris yang diawali `#` akan diabaikan |
| Prefix `export` | `export EMAIL_USERNAME=...` juga dikenali |
| Baris kosong | Diabaikan |

**Kunci yang dikenali** (case-insensitive — cukup pakai kunci utama):

| Fungsi | Kunci utama | Alias lain yang diterima |
|---|---|---|
| Username | `EMAIL_USERNAME` | `SMTP_USERNAME`, `USERNAME`, `USER`, `EMAIL` |
| Password | `EMAIL_PASSWORD` | `SMTP_PASSWORD`, `PASSWORD`, `PASS` |
| Host SMTP | `SMTP_HOST` | — (wajib diisi) |
| Port SMTP | `SMTP_PORT_STARTTLS`, `SMTP_PORT_SSL` | — (opsional; default 587 / 465) |

**Verifikasi** — setelah terisi, jalankan dry-run. Jika muncul
`Login sebagai: akun_anda@...`, berarti `.env` sudah terbaca dengan benar:

```bash
python3 send_email.py --csv recipients_contoh.csv --content email_contoh.txt \
       --subject "Tes" --dry-run
```

> ⚠️ **Jangan bagikan `.env`** — file ini berisi password asli. `.gitignore`
> sudah disiapkan agar file ini tidak ikut ter-commit ke Git. Yang **aman**
> dibagikan adalah `.env.example` (template tanpa password sungguhan).

### Langkah 2 — Siapkan data

**Daftar penerima** (`recipients.csv`) — minimal ada kolom email:

```csv
name,email
Budi Santoso,budi.santoso@example.com
Siti Aminah,siti.aminah@example.com
```

**Kolom opsional** (header boleh salah satu alias yang disebut di bawah):

| Kolom | Alias diterima | Fungsi |
|---|---|---|
| `name` | `nama`, `first_name`, `fullname` | Nama untuk placeholder `{name}` |
| `subject` | `subjek` | Subjek khusus penerima (menimpa `--subject`) |
| `content` | `body`, `isi`, `file_content` | **File isi email khusus** penerima (`.txt`/`.html`) |
| `attachments` | `attachment`, `lampiran`, `files` | **Lampiran khusus** penerima, dipisah `\|` atau `;` |

**Isi email** — buat file `email.html` atau `email.txt`. Placeholder yang
didukung (aman untuk CSS di HTML):

```text
Halo {name},

Email Anda: {email}
```

**Subjek** — bisa dari `--subject`, dari file (`--subject-file subject.txt`),
atau dari kolom `subject` di CSV.

### Langkah 3 — Pratinjau (dry-run) ⭐ wajib sebelum kirim

```bash
python3 send_email.py --csv recipients.csv --content email.html \
       --subject "Undangan ICSEEBA 2027" --dry-run
```

Mode ini **tidak mengirim email apa pun** — hanya menampilkan daftar penerima,
subject, preview body, dan lampiran.

### Langkah 4 — Kirim sungguhan

```bash
# Tanpa lampiran
python3 send_email.py --csv recipients.csv --content email.html \
       --subject "Undangan ICSEEBA 2027"

# Dengan lampiran (boleh banyak file / pola glob)
python3 send_email.py --csv recipients.csv --content email.html \
       --subject "Undangan ICSEEBA 2027" \
       --attach "GB-ITIKAF-BARENG-BANG-ISYA-DI-MADINAH-14D-OMAN.pdf" \
       --attach "dokumen/tambahan.docx" \
       --attach "lampiran/*.xlsx"

# Dengan subjek personalisasi
python3 send_email.py --csv recipients.csv --content email.txt \
       --subject "Halo {name}, Undangan untuk Anda"
```

### Semua opsi CLI

| Opsi | Wajib? | Keterangan |
|---|---|---|
| `--csv FILE` | ✅ | File CSV daftar penerima |
| `--content FILE` | ✅ | Isi email: `.txt` atau `.html` |
| `--subject TEXT` | ✅* | Subjek (boleh `{name}`/`{email}`) |
| `--subject-file FILE` | ✅* | Subjek dibaca dari file (menimpa `--subject`) |
| `--attach FILE [FILE...]` | – | Lampiran; boleh banyak & pola glob (`*.pdf`) |
| `--credentials FILE` | – | File `.env` kredensial (default: `.env`) |
| `--dry-run` | – | Pratinjau tanpa mengirim |
| `--report FILE` | – | File laporan hasil CSV (default: `hasil_kirim_<waktu>.csv`) |
| `--log FILE` | – | File log teks (default: `log_kirim_<waktu>.txt`) |
| `--no-report` | – | Tanpa file laporan CSV |
| `--no-log` | – | Tanpa file log teks |

\* Minimal salah satu dari `--subject` / `--subject-file` / kolom `subject` di CSV.
\* Kolom `subject` di CSV juga menimpa subjek per penerima.

Lihat bantuan lengkap:

```bash
python3 send_email.py --help
```

---

## 🎯 Konten & Lampiran Berbeda per Penerima

Setiap baris CSV bisa punya **isi email dan lampiran sendiri-sendiri**
(lebih dari satu file memakai pemisah `|` atau `;`; glob juga boleh):

```csv
name,email,content,attachments,subject
Budi,budi@example.com,mail/budi.html,doc/budi.pdf|foto/budi.jpg,Undangan Budi
Siti,siti@example.com,mail/siti.txt,doc/siti.pdf,Undangan Siti
Andi,andi@example.com,,,Undangan Umum
```

**Aturan main:**

| Kolom CSV | Jika terisi | Jika kosong |
|---|---|---|
| `content` | Menggantikan `--content` untuk penerima ini | Pakai `--content` global |
| `attachments` | **Digabungkan** dengan `--attach` global | Pakai `--attach` global |
| `subject` | Menggantikan `--subject` untuk penerima ini | Pakai `--subject` global |

Contoh pemakaian (kolom `content`/`attachments` bikin `--content` tetap wajib
sebagai cadangan untuk baris yang kosong):

```bash
python3 send_email.py --csv recipients_custom_contoh.csv \
       --content email_contoh.html --subject "Undangan" --dry-run
```

> ℹ️ Semua file konten & lampiran **divalidasi sebelum login SMTP** —
> jika ada path yang salah, script langsung berhenti tanpa mengirim
> email apa pun (tidak ada pengiriman setengah jalan).

Contoh lengkap ada di `recipients_custom_contoh.csv`.

---

## 📋 Log & Laporan Hasil Pengiriman

Setiap kali dijalankan, script membuat **dua file otomatis** di folder yang
sama dengan script (ber-stempel waktu, tidak saling menimpa):

| File | Isi |
|---|---|
| `hasil_kirim_<waktu>.csv` | Laporan status **per penerima** (dibuka di Excel/Sheets) |
| `log_kirim_<waktu>.txt` | Log lengkap seluruh output konsol (untuk debugging) |

**Kolom laporan CSV:**

| Kolom | Keterangan |
|---|---|
| `email`, `name`, `subject` | Data penerima & subjek yang dikirim |
| `status` | `TERKIRIM` · `GAGAL` · `BELUM` |
| `percobaan` | Berapa kali percobaan kirim dilakukan (retry) |
| `waktu` | Timestamp hasil (`YYYY-MM-DD HH:MM:SS`) |
| `keterangan` | Pesan error (jika GAGAL) atau catatan (mis. `dry-run`, `dibatalkan/diinterupsi`) |
| `lampiran` | Daftar file lampiran yang dilampirkan |

**Makna status:**

- ✅ **TERKIRIM** — email diterima server SMTP
- ❌ **GAGAL** — gagal setelah semua retry (error ada di `keterangan`)
- ⏳ **BELUM** — belum terkirim: proses diinterupsi (Ctrl+C), crash, atau mode dry-run

**Keandalan:** laporan ditulis **baris demi baris** setelah setiap penerima —
jika proses terhenti di tengah jalan, baris yang sudah terkirim tetap utuh
di file, dan sisa penerima otomatis ditandai `BELUM`.

```bash
# Nama file kustom
python3 send_email.py --csv recipients.csv --content email.html \
       --subject "Tes" --report hasil_laporan.csv --log run.log --dry-run

# Tanpa file laporan/log sama sekali
python3 send_email.py --csv recipients.csv --content email.html \
       --subject "Tes" --no-report --no-log --dry-run
```

---

## ⚙️ Cara Kerja & Pengaturan Anti-Spam

Urutan pengiriman:

1. Baca kredensial & konfigurasi dari `.env` → login SMTP **sekali** ke
   `SMTP_HOST` (STARTTLS, fallback SSL)
2. Baca & validasi CSV (skip kosong, format invalid, duplikat)
3. Kirim **satu per satu** dengan **jeda acak 4.0–5.0 detik** antar email
4. Gagal? Retry maksimal 2x (dengan reconnect), lalu lanjut ke penerima berikutnya
5. Tampilkan ringkasan berhasil/gagal

Pengaturan di bagian atas `send_email.py`:

```python
MIN_DELAY = 4.0      # detik — jeda minimum antar email
MAX_DELAY = 5.0      # detik — jeda maksimum antar email
MAX_RETRY = 2        # percobaan ulang per penerima
MAX_ATTACH_SIZE_MB   # batas ukuran lampiran (default 20 MB)
```

Host & port SMTP diatur di `.env` (`SMTP_HOST`, `SMTP_PORT_STARTTLS`, `SMTP_PORT_SSL`).

**Tips menjaga reputasi pengirim:**

- Kirim bertahap, mis. maks **50–100 email/hari** di awal
- Selalu dry-run dulu, kirim ke 1–2 alamat percobaan, baru massal
- Personalisasi `{name}` membuat konten tidak identik antar penerima
- Jangan lampirkan file > 20 MB (bisa ditolak server Zimbra)

---

## 🔍 Troubleshooting

| Gejala | Penyebab / Solusi |
|---|---|
| `File kredensial tidak ditemukan: .../.env` | Belum buat `.env`. Jalankan: `cp .env.example .env` lalu isi |
| `EMAIL_USERNAME / EMAIL_PASSWORD tidak ditemukan` | Salah format di `.env`. Pastikan persis `EMAIL_USERNAME=...` dan `EMAIL_PASSWORD=...` |
| `Kolom email tidak ditemukan di CSV` | Header CSV tidak punya kolom `email`/`to`/`alamat`. Cek baris pertama CSV |
| `Authentication failed` saat login | Username/password salah, atau akun terkunci. Coba login dulu di webmail/portal email Anda |
| `SMTP_HOST belum diisi di file .env` | Tambahkan `SMTP_HOST='smtp.example.com'` ke `.env` (lihat `.env.example`) |
| `STARTTLS gagal ... mencoba SSL` | Informasi saja — script otomatis fallback ke port 465 |
| Email masuk folder Spam penerima | Kurangi volume/hari, periksa konten, gunakan personalisasi `{name}`, kirim bertahap |
| Lampiran ditolak server | Total > ~20 MB. Kecilkan file atau kirim via link (Google Drive dsb.) |
| `Percobaan 1/2 gagal: ...` lalu sukses | Koneksi sempat putus — script otomatis reconnect dan retry |

---

## 📤 Cara Aman Membagikan Script ke Teman

Yang **boleh** dibagikan:

- `send_email.py`, `README.md`, `.env.example`, `LICENSE`
- `recipients_contoh.csv`, `email_contoh.html`, `email_contoh.txt`
- `.gitignore`

Yang **JANGAN** dibagikan:

- ❌ `.env` (berisi password asli)
- ❌ File CSV berisi daftar email asli penerima (hak privasi)

Checklist sebelum share:

```bash
# 1. Pastikan .env tidak ikut ter-copy (atau hapus dulu isinya)
# 2. Kirim hanya file yang diperlukan, contoh:
zip -r email-sender.zip send_email.py README.md LICENSE .env.example \
    .gitignore recipients_contoh.csv email_contoh.html email_contoh.txt

# 3. Teman Anda tinggal:
unzip email-sender.zip
cp .env.example .env     # lalu isi kredensial miliknya sendiri
python3 send_email.py --csv recipients.csv --content email.html \
       --subject "Tes" --dry-run
```

---

## ❓ FAQ

**Q: Perlu install library tambahan?**
Tidak. Hanya Python 3.10+ standar (`smtplib`, `ssl`, `csv`, `email`).

**Q: Apakah password ada di dalam script?**
Tidak. Script hanya membaca `.env` — lihat `read_credentials()`.

**Q: Bisa kirim ke ribuan penerima?**
Bisa, tapi server punya batas kuota. Disarankan bertahap (50–100/hari di awal)
dan perhatikan laporan ringkasan di akhir proses.

**Q: Format apa saja yang didukung sebagai lampiran?**
Semua: PDF, DOCX, XLSX, PPTX, JPG, PNG, ZIP, dll. MIME type dideteksi otomatis
dari ekstensi; ekstensi tak dikenal dikirim sebagai `application/octet-stream`.

**Q: Bisa subjek berbeda per penerima?**
Bisa — tambahkan kolom `subject` di CSV (menimpa `--subject`).

---

## 📜 Lisensi

Proyek ini berlisensi **MIT** — lihat [LICENSE](LICENSE).
