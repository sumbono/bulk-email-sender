#!/usr/bin/env python3
"""
send_email.py — Otomasi pengiriman email massal via server SMTP.

====================================================================
APA INI?
====================================================================
Script Python tanpa dependensi eksternal (hanya standard library)
untuk mengirim email massal melalui server SMTP apa pun (host & port
diatur di file .env). Sudah diuji pada server Zimbra. Cocok untuk
undangan, pengumuman, atau newsletter acara.

====================================================================
FITUR
====================================================================
* Kredensial dibaca dari file .env — TIDAK ada di dalam script,
  sehingga aman dibagikan ke orang lain (template: .env.example)
* Daftar penerima dibaca dari CSV (kolom wajib: email; opsional:
  name, subject)
* Isi email dari file .txt (plain text) atau .html (HTML dikirim
  sebagai multipart/alternative: versi teks + versi HTML)
* Lampiran file: PDF, DOCX, XLSX, gambar, dll — MIME type dideteksi
  otomatis dari ekstensi file
* Personalisasi placeholder {name} dan {email} per penerima
* Anti-spam: jeda acak 4-5 detik antar email, skip baris invalid /
  duplikat, dan percobaan ulang (retry) terbatas
* Mode --dry-run untuk pratinjau tanpa mengirim email apa pun
* Laporan hasil pengiriman CSV per penerima (TERKIRIM / GAGAL / BELUM)
  + file log teks berisi seluruh output — default: hasil_kirim_<waktu>.csv
  dan log_kirim_<waktu>.txt (matikan dengan --no-report / --no-log)

====================================================================
FILE YANG DIBUTUHKAN
====================================================================
.env            Kredensial & konfigurasi SMTP (salin dari .env.example):
                  EMAIL_USERNAME='akun_anda@example.com'
                  EMAIL_PASSWORD='password_anda'
                  SMTP_HOST='smtp.example.com'
                  SMTP_PORT_STARTTLS='587'   # opsional
                  SMTP_PORT_SSL='465'        # opsional
recipients.csv  Daftar penerima. Contoh:
                  name,email
                  Budi Santoso,budi@example.com
                  Siti Aminah,siti@example.com

                Kolom OPSIONAL per penerima (menimpa --content/--attach global):
                  content     path file isi email (.txt/.html) milik penerima
                  attachments path lampiran, dipisah '|' atau ';' (boleh glob)
                  subject     subjek khusus penerima
                Contoh:
                  name,email,content,attachments,subject
                  Budi,budi@x.com,mail/budi.html,doc/budi.pdf|foto/budi.jpg,Undangan Budi
                  Siti,siti@x.com,mail/siti.txt,doc/siti.pdf,Undangan Siti
email.html      Isi email (boleh .html atau .txt). Placeholder yang
                didukung: {name} dan {email}
subject.txt     Opsional — subjek dari file (alternatif --subject)

====================================================================
CARA PAKAI (ringkas — lengkap di README.md)
====================================================================
# 1. Siapkan .env (sekali saja):
cp .env.example .env        # lalu isi EMAIL_USERNAME, EMAIL_PASSWORD, SMTP_HOST

# 2. Pratinjau tanpa mengirim:
python3 send_email.py --csv recipients.csv --content email.html \\
       --subject "Judul Email" --dry-run

# 3. Kirim sungguhan (dengan lampiran opsional):
python3 send_email.py --csv recipients.csv --content email.html \\
       --subject "Judul Email" --attach lampiran.pdf

# 4. Lihat semua opsi:
python3 send_email.py --help

====================================================================
CATATAN
====================================================================
* KODE SUDAH DIUJI pada server Zimbra: login, kirim, & lampiran
  terbukti jalan. Provider SMTP lain (Gmail, Outlook, dll.) BELUM
  diuji — sesuaikan SMTP_HOST / SMTP_PORT_STARTTLS / SMTP_PORT_SSL
  di file .env.
* Jeda antar email diatur oleh konstanta MIN_DELAY / MAX_DELAY
  (default 4.0-5.0 detik) di bagian atas script.
* Batas ukuran lampiran diatur MAX_ATTACH_SIZE_MB (default 20 MB).
* JANGAN bagikan file .env ke siapa pun — berisi password login.
* Kirim bertahap pada awalnya (mis. maks 50-100 email/hari) untuk
  menjaga reputasi pengirim dan menghindari limit kuota server.
"""

from __future__ import annotations

import argparse
import csv
import mimetypes
import random
import re
import smtplib
import ssl
import sys
import time
from email.message import EmailMessage
from pathlib import Path

# ---------------------------------------------------------------------------
# Konfigurasi default (bisa di-override lewat CLI)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CREDENTIAL_FILE = BASE_DIR / ".env"  # kredensial & konfigurasi SMTP di .env
MIN_DELAY = 4.0            # detik, jeda minimum antar email (anti-spam)
MAX_DELAY = 5.0            # detik, jeda maksimum antar email (anti-spam)
MAX_RETRY = 2              # percobaan ulang maksimum per penerima
# Host & port SMTP TIDAK di-hardcode — baca dari .env:
#   SMTP_HOST (wajib), SMTP_PORT_STARTTLS (default 587), SMTP_PORT_SSL (default 465)

# Kolom CSV yang diterima sebagai alamat email
EMAIL_COLUMNS = ("email", "to", "alamat", "address", "mail")
NAME_COLUMNS = ("name", "nama", "first_name", "fullname")
SUBJECT_COLUMNS = ("subject", "subjek")
# Kolom opsional untuk konten & lampiran PER PENERIMA
CONTENT_COLUMNS = ("content", "body", "isi", "file_content")
ATTACH_COLUMNS = ("attachments", "attachment", "lampiran", "files")

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

# Batas ukuran lampiran (Zimbra umumnya membatasi ~10-25 MB per email)
MAX_ATTACH_SIZE_MB = 20

# Kolom file laporan hasil pengiriman (CSV)
REPORT_COLUMNS = ("email", "name", "subject", "status",
                  "percobaan", "waktu", "keterangan", "lampiran")


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def load_env(path: Path) -> dict[str, str]:
    """Baca file .env format KEY=VALUE menjadi dict (kunci di-lowercase).

    Mendukung: baris kosong, komentar (#), prefix `export `, dan nilai
    yang diapit tanda kutip (single/double).
    """
    if not path.is_file():
        sys.exit(f"[ERROR] File .env tidak ditemukan: {path}\n"
                 f"        Salin template lalu isi: cp .env.example .env")

    env: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if not m:
            continue  # bukan format KEY=VALUE — abaikan
        key, val = m.group(1).lower(), m.group(2).strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]  # buang tanda kutip pembungkus
        env.setdefault(key, val)
    return env


def read_credentials(env: dict[str, str]) -> tuple[str, str]:
    """Ambil username & password dari hasil load_env().

    Kunci yang dikenali (case-insensitive):
      Username : EMAIL_USERNAME, SMTP_USERNAME, USERNAME, USER, EMAIL
      Password : EMAIL_PASSWORD, SMTP_PASSWORD, PASSWORD, PASS
    """
    user_keys = ("email_username", "smtp_username", "username", "user", "email")
    pass_keys = ("email_password", "smtp_password", "password", "pass")
    username = next((env[k] for k in user_keys if env.get(k)), "")
    password = next((env[k] for k in pass_keys if env.get(k)), "")
    if not username or not password:
        sys.exit("[ERROR] EMAIL_USERNAME / EMAIL_PASSWORD tidak ditemukan di file .env\n"
                 "        Pastikan formatnya: EMAIL_USERNAME='akun_anda@example.com'")
    return username, password


def read_smtp_config(env: dict[str, str]) -> tuple[str, int, int]:
    """Ambil konfigurasi SMTP dari .env -> (host, port_starttls, port_ssl).

    SMTP_HOST wajib; port opsional (default 587 STARTTLS / 465 SSL).
    """
    host = env.get("smtp_host", "")
    if not host:
        sys.exit("[ERROR] SMTP_HOST belum diisi di file .env\n"
                 "        Tambahkan baris: SMTP_HOST='smtp.example.com'")
    try:
        port_starttls = int(env.get("smtp_port_starttls", "587"))
        port_ssl = int(env.get("smtp_port_ssl", "465"))
    except ValueError:
        sys.exit("[ERROR] SMTP_PORT_STARTTLS / SMTP_PORT_SSL harus berupa angka di .env")
    return host, port_starttls, port_ssl


def read_recipients(csv_path: Path) -> list[dict[str, str]]:
    """Baca penerima dari CSV. Header bebas, tetapi minimal ada kolom email."""
    if not csv_path.is_file():
        sys.exit(f"[ERROR] File CSV tidak ditemukan: {csv_path}")

    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            sys.exit("[ERROR] File CSV kosong atau tanpa header.")

        headers = [h.strip() for h in reader.fieldnames]
        lower_map = {h.lower(): h for h in headers}

        email_col = next((lower_map[c] for c in EMAIL_COLUMNS if c in lower_map), None)
        if email_col is None:
            sys.exit(f"[ERROR] Kolom email tidak ditemukan di CSV. Header: {headers}. "
                     f"Gunakan salah satu dari: {', '.join(EMAIL_COLUMNS)}")

        name_col = next((lower_map[c] for c in NAME_COLUMNS if c in lower_map), None)
        subject_col = next((lower_map[c] for c in SUBJECT_COLUMNS if c in lower_map), None)
        content_col = next((lower_map[c] for c in CONTENT_COLUMNS if c in lower_map), None)
        attach_col = next((lower_map[c] for c in ATTACH_COLUMNS if c in lower_map), None)

        recipients: list[dict[str, str]] = []
        seen: set[str] = set()
        for idx, row in enumerate(reader, start=2):  # baris 1 = header
            email = (row.get(email_col) or "").strip()
            if not email:
                print(f"  [SKIP] Baris {idx}: email kosong.")
                continue
            if not EMAIL_RE.match(email):
                print(f"  [SKIP] Baris {idx}: format email tidak valid -> {email}")
                continue
            key = email.lower()
            if key in seen:
                print(f"  [SKIP] Baris {idx}: duplikat -> {email}")
                continue
            seen.add(key)
            recipients.append({
                "email": email,
                "name": (row.get(name_col) or "").strip() if name_col else "",
                "subject": (row.get(subject_col) or "").strip() if subject_col else "",
                # Konten & lampiran khusus penerima ini (opsional; kosong = pakai global)
                "content": (row.get(content_col) or "").strip() if content_col else "",
                "attachments": (row.get(attach_col) or "").strip() if attach_col else "",
            })
    return recipients


def read_content(path: Path) -> tuple[str, str]:
    """Kembalikan (isi_konten, subtype). subtype: 'plain' untuk .txt, 'html' untuk .html/.htm."""
    if not path.is_file():
        sys.exit(f"[ERROR] File konten tidak ditemukan: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        sys.exit(f"[ERROR] File konten kosong: {path}")
    subtype = "html" if path.suffix.lower() in (".html", ".htm") else "plain"
    return text, subtype


def resolve_attachments(patterns: list[str], label: str = "") -> list[Path]:
    """Resolusi daftar path/glob lampiran. Error jika ada file yang tidak ditemukan.

    `label` diawal pesan error/cetak (mis. "[budi@example.com]") agar mudah
    menelusuri lampiran milik penerima mana yang bermasalah.
    """
    files: list[Path] = []
    seen: set[Path] = set()
    for pat in patterns:
        p = Path(pat)
        matches: list[Path]
        if any(ch in pat for ch in "*?["):
            # Pola glob — cari relatif ke direktori pola (atau direktori script)
            base = p.parent if str(p.parent) != "." else BASE_DIR
            matches = sorted(base.glob(p.name))
            if not matches:
                sys.exit(f"[ERROR]{label} Pola lampiran tidak cocok dengan file apa pun: {pat}")
        else:
            if not p.is_file():
                sys.exit(f"[ERROR]{label} File lampiran tidak ditemukan: {pat}")
            matches = [p]

        for m in matches:
            rp = m.resolve()
            if rp in seen:
                continue
            seen.add(rp)
            files.append(rp)

    total = sum(f.stat().st_size for f in files)
    total_mb = total / (1024 * 1024)
    print(f"{label}Lampiran: {len(files)} file, total {total_mb:.2f} MB")
    for f in files:
        size_mb = f.stat().st_size / (1024 * 1024)
        print(f"{label}  - {f.name} ({size_mb:.2f} MB)")
        if size_mb > MAX_ATTACH_SIZE_MB:
            print(f"    [PERINGATAN] Melebihi {MAX_ATTACH_SIZE_MB} MB — kemungkinan ditolak server.")
    if total_mb > MAX_ATTACH_SIZE_MB:
        print(f"  [PERINGATAN] Total lampiran {total_mb:.2f} MB melebihi {MAX_ATTACH_SIZE_MB} MB.")
    return files


def personalize(template: str, row: dict[str, str]) -> str:
    """Ganti placeholder {name} dan {email}. Placeholder lain diabaikan (aman untuk CSS/HTML)."""
    def repl(m: re.Match) -> str:
        key = m.group(1).lower()
        if key == "name":
            return row.get("name") or row["email"].split("@")[0]
        if key == "email":
            return row["email"]
        return m.group(0)
    return re.sub(r"\{(name|email)\}", repl, template, flags=re.I)


# ---------------------------------------------------------------------------
# Laporan hasil (CSV)
# ---------------------------------------------------------------------------
def append_report_row(path: Path, item: dict, status: str, attempts: int,
                      error: str = "", when: str = "", note: str = "") -> None:
    """Tulis satu baris ke laporan CSV (header otomatis bila file masih baru).

    Dipanggil baris-demi-baris agar laporan tetap utuh walau proses
    diinterupsi (Ctrl+C) atau crash di tengah pengiriman.
    """
    is_new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(REPORT_COLUMNS)
        row = item["row"]
        writer.writerow([
            row["email"],
            row["name"],
            item["subject"],
            status,                                   # TERKIRIM / GAGAL / BELUM
            attempts,
            when or time.strftime("%Y-%m-%d %H:%M:%S"),
            error or note,
            "; ".join(a.name for a in item["attachments"]),
        ])


# ---------------------------------------------------------------------------
# Pengiriman
# ---------------------------------------------------------------------------
def build_message(
    sender: str,
    to_addr: str,
    subject: str,
    body: str,
    subtype: str,
    attachments: list[Path] | None = None,
) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to_addr
    msg["Subject"] = subject
    if subtype == "html":
        msg.set_content("Email ini berisi versi HTML. Jika tidak tampil, aktifkan HTML pada klien email Anda.")
        msg.add_alternative(body, subtype="html")
    else:
        msg.set_content(body)

    # Lampiran (PDF, DOCX, XLSX, gambar, dll) — MIME type deteksi otomatis dari ekstensi
    for f in attachments or []:
        ctype, encoding = mimetypes.guess_type(f.name)
        if ctype is None or encoding is not None:
            ctype = "application/octet-stream"
        maintype, _, sub = ctype.partition("/")
        msg.add_attachment(
            f.read_bytes(),
            maintype=maintype,
            subtype=sub,
            filename=f.name,
        )
    return msg


def connect_smtp(username: str, password: str, host: str,
                 port_starttls: int, port_ssl: int) -> smtplib.SMTP:
    """Coba STARTTLS dulu, lalu fallback SSL. Login langsung di sini."""
    context = ssl.create_default_context()

    try:
        server = smtplib.SMTP(host, port_starttls, timeout=30)
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(username, password)
        print(f"  Terhubung via {host}:{port_starttls} (STARTTLS)")
        return server
    except Exception as e:
        print(f"  STARTTLS gagal ({e}), mencoba SSL {port_ssl}...")

    server = smtplib.SMTP_SSL(host, port_ssl, timeout=30, context=context)
    server.ehlo()
    server.login(username, password)
    print(f"  Terhubung via {host}:{port_ssl} (SSL)")
    return server


def send_all(args: argparse.Namespace) -> None:
    env = load_env(Path(args.credentials))
    username, password = read_credentials(env)
    smtp_host, smtp_port_starttls, smtp_port_ssl = read_smtp_config(env)
    print(f"Login sebagai: {username}")
    print(f"SMTP server  : {smtp_host}:{smtp_port_starttls} "
          f"(fallback SSL :{smtp_port_ssl})")

    recipients = read_recipients(Path(args.csv))
    if not recipients:
        sys.exit("[ERROR] Tidak ada penerima valid di CSV.")
    print(f"Total penerima valid: {len(recipients)}")

    body_template, subtype = read_content(Path(args.content))
    print(f"Konten default: {args.content} ({'HTML' if subtype == 'html' else 'plain text'})")

    global_attachments: list[Path] = []
    if args.attach:
        global_attachments = resolve_attachments(args.attach, label="[global] ")

    subject_template = args.subject
    if args.subject_file:
        subject_template = Path(args.subject_file).read_text(encoding="utf-8").strip()
    if not subject_template and not any(r["subject"] for r in recipients):
        sys.exit("[ERROR] Subjek belum diisi. Gunakan --subject atau --subject-file "
                 "(atau sediakan kolom 'subject' di CSV).")

    # ---------------------------------------------------------------
    # Susun RENCANA KIRIM per penerima. SEMUA divalidasi di sini
    # (file konten & lampiran ada, dll) SEBELUM login & kirim apa pun.
    # Kolom CSV per penerima menimpa --content / --attach global.
    # ---------------------------------------------------------------
    plan: list[dict] = []
    for row in recipients:
        label = f"[{row['email']}]"

        # Isi email: kolom 'content' di CSV menimpa --content global
        if row["content"]:
            cpath = Path(row["content"])
            if not cpath.is_file():
                sys.exit(f"[ERROR]{label} File konten tidak ditemukan: {cpath}")
            body, st = read_content(cpath)
        else:
            body, st = body_template, subtype
        body = personalize(body, row)

        # Lampiran: gabungan lampiran global + kolom 'attachments' di CSV
        # (pisah dengan '|' atau ';', mendukung glob)
        atts = list(global_attachments)
        if row["attachments"]:
            specs = [s.strip() for s in re.split(r"[|;]", row["attachments"]) if s.strip()]
            atts.extend(resolve_attachments(specs, label=f"{label} "))
        uniq: list[Path] = []
        seen_files: set[Path] = set()
        for a in atts:
            if a not in seen_files:
                seen_files.add(a)
                uniq.append(a)

        plan.append({
            "row": row,
            "subject": personalize(row["subject"] or subject_template, row),
            "body": body,
            "subtype": st,
            "attachments": uniq,
        })

    # File laporan hasil — hapus dulu bila sudah ada (mulai dari baru)
    report_path: Path | None = Path(args.report) if args.report else None
    if report_path and report_path.exists():
        report_path.unlink()

    if args.dry_run:
        print("\n=== MODE DRY RUN (tidak ada email yang dikirim) ===")
        for i, item in enumerate(plan, 1):
            row = item["row"]
            print(f"\n[{i}/{len(plan)}] Kepada: {row['email']}"
                  + (f" ({row['name']})" if row["name"] else ""))
            print(f"  Subject : {item['subject']}")
            preview = item["body"].replace("\n", " ")
            print(f"  Body    : {preview[:120]}{'...' if len(preview) > 120 else ''}")
            if item["attachments"]:
                print(f"  Lampiran: {', '.join(a.name for a in item['attachments'])}")
        if report_path:
            for item in plan:
                append_report_row(report_path, item, "BELUM", 0,
                                  note="dry-run (belum dikirim)")
        print(f"\nSelesai dry-run. {len(plan)} email akan dikirim pada mode nyata.")
        if report_path:
            print(f"Laporan  : {report_path}")
        return

    # Koneksi & login sekali, lalu kirim per penerima dengan jeda 4-5 detik
    server = connect_smtp(username, password, smtp_host,
                          smtp_port_starttls, smtp_port_ssl)
    ok, failed = 0, []
    written: set[int] = set()  # indeks plan yang sudah tercatat di laporan

    try:
        for i, item in enumerate(plan, 1):
            row = item["row"]
            to_addr = row["email"]
            msg = build_message(username, to_addr, item["subject"], item["body"],
                                item["subtype"], item["attachments"])

            print(f"\n[{i}/{len(plan)}] Mengirim ke {to_addr}"
                  + (f" ({row['name']})" if row["name"] else "")
                  + f" | Subjek: {item['subject']}")

            last_err: Exception | None = None
            used_attempts = 0
            for attempt in range(1, MAX_RETRY + 1):
                used_attempts = attempt
                try:
                    server.send_message(msg)
                    last_err = None
                    break
                except (smtplib.SMTPException, OSError) as e:
                    last_err = e
                    print(f"  Percobaan {attempt}/{MAX_RETRY} gagal: {e}")
                    if attempt < MAX_RETRY:
                        time.sleep(3)
                        # Koneksi mungkin putus — coba hubungkan ulang
                        try:
                            server.quit()
                        except Exception:
                            pass
                        server = connect_smtp(username, password, smtp_host,
                                              smtp_port_starttls, smtp_port_ssl)

            when = time.strftime("%Y-%m-%d %H:%M:%S")
            if last_err is None:
                ok += 1
                print(f"  OK terkirim. ({when})")
                if report_path:
                    append_report_row(report_path, item, "TERKIRIM",
                                      used_attempts, when=when)
                    written.add(i)
            else:
                failed.append((to_addr, str(last_err)))
                print(f"  GAGAL: {last_err}")
                if report_path:
                    append_report_row(report_path, item, "GAGAL", used_attempts,
                                      error=str(last_err), when=when)
                    written.add(i)

            # Jeda anti-spam 4-5 detik (tidak delay setelah email terakhir)
            if i < len(plan):
                delay = round(random.uniform(MIN_DELAY, MAX_DELAY), 2)
                print(f"  Jeda {delay} detik sebelum penerima berikutnya...")
                time.sleep(delay)
    except KeyboardInterrupt:
        print("\n[INTERRUPTED] Pengiriman dihentikan user (Ctrl+C).")
    finally:
        try:
            server.quit()
        except Exception:
            pass
        # Sisa penerima yang belum sempat dicoba tetap masuk laporan
        if report_path:
            for i, item in enumerate(plan, 1):
                if i not in written:
                    append_report_row(report_path, item, "BELUM", 0,
                                      note="dibatalkan/diinterupsi sebelum terkirim")
                    written.add(i)

    not_sent = len(plan) - ok - len(failed)
    print("\n=== RINGKASAN ===")
    print(f"Terkirim : {ok}/{len(plan)}")
    if failed:
        print(f"Gagal    : {len(failed)}")
        for addr, err in failed:
            print(f"  - {addr}: {err}")
    if not_sent:
        print(f"Belum    : {not_sent} (dibatalkan/diinterupsi sebelum terkirim)")
    if report_path:
        print(f"Laporan  : {report_path}")
    if args.log:
        print(f"Log      : {args.log}")
    if failed:
        sys.exit(1)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Kirim email massal via server SMTP dengan jeda anti-spam 4-5 detik.")
    p.add_argument("--csv", required=True,
                   help="File CSV daftar penerima (kolom wajib: email; opsional: name, subject)")
    p.add_argument("--content", required=True,
                   help="File isi email: .txt (plain) atau .html (HTML)")
    p.add_argument("--subject", default="",
                   help="Subjek email (boleh pakai placeholder {name}/{email})")
    p.add_argument("--subject-file", default="",
                   help="Baca subjek dari file teks (diutamakan atas --subject)")
    p.add_argument("--attach", nargs="+", default=[], metavar="FILE",
                   help="File lampiran (PDF, DOCX, XLSX, gambar, dll). Boleh lebih dari satu "
                        "dan mendukung pola glob, contoh: --attach undangan.pdf --attach 'dok/*.docx'")
    p.add_argument("--credentials", default=str(DEFAULT_CREDENTIAL_FILE),
                   help=f"File kredensial format .env (default: {DEFAULT_CREDENTIAL_FILE.name} di folder script)")
    p.add_argument("--dry-run", action="store_true",
                   help="Tampilkan rencana kirim tanpa mengirim email")
    p.add_argument("--report", default="", metavar="FILE",
                   help="File laporan hasil kirim (CSV). Default: hasil_kirim_<waktu>.csv")
    p.add_argument("--log", default="", metavar="FILE",
                   help="File log teks (semua output konsol). Default: log_kirim_<waktu>.txt")
    p.add_argument("--no-report", action="store_true",
                   help="Tidak membuat file laporan CSV")
    p.add_argument("--no-log", action="store_true",
                   help="Tidak membuat file log teks")
    return p.parse_args()


class Tee:
    """Tulis output ke beberapa stream sekaligus (konsol + file log)."""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, data: str) -> int:
        for s in self.streams:
            s.write(data)
            s.flush()
        return len(data)

    def flush(self) -> None:
        for s in self.streams:
            s.flush()


def main() -> None:
    args = parse_args()
    random.seed()  # seed acak dari OS

    # Default nama file laporan & log (ber-stempel waktu, bisa di-override CLI)
    ts = time.strftime("%Y%m%d_%H%M%S")
    if args.no_report:
        args.report = ""
    elif not args.report:
        args.report = str(BASE_DIR / f"hasil_kirim_{ts}.csv")
    if args.no_log:
        args.log = ""
    elif not args.log:
        args.log = str(BASE_DIR / f"log_kirim_{ts}.txt")

    # Semua print ikut tercatat ke file log
    log_file = None
    if args.log:
        log_file = open(args.log, "w", encoding="utf-8")
        sys.stdout = Tee(sys.__stdout__, log_file)
        print(f"Log output   : {args.log}")
    if args.report:
        print(f"Laporan hasil: {args.report}")

    try:
        send_all(args)
    finally:
        if log_file:
            sys.stdout = sys.__stdout__
            log_file.close()


if __name__ == "__main__":
    main()

