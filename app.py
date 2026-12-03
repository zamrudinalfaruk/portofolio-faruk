"""Portofolio / CV Dinamis - Flask + SQLite.

Halaman publik : /
Dasbor admin   : /admin (wajib login)
"""
import os
import re
import secrets
import uuid
from functools import wraps
from urllib.parse import urlparse

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

import db as database

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if os.environ.get("FLASK_ENV") == "development":
    UPLOAD_DIR = "/tmp/uploads"
else:
    UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-ganti-di-produksi")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.teardown_appcontext(database.close_db)

with app.app_context():
    database.init_db()

# ---------------------------------------------------------------- konfigurasi
# Satu definisi per bagian -> dipakai untuk form, validasi, dan CRUD generik.
SECTIONS = {
    "skills": {
        "label": "Skill", "plural": "Skill", "order": "category, level DESC",
        "columns": ["name", "category", "level"],
        "fields": [
            {"name": "name", "label": "Nama skill", "type": "text", "required": True, "max": 60},
            {"name": "category", "label": "Kategori", "type": "text", "required": True, "max": 40,
             "hint": "Contoh: Backend, Frontend, Tools"},
            {"name": "level", "label": "Tingkat penguasaan (0-100)", "type": "number",
             "required": True, "min": 0, "max": 100},
        ],
    },
    "experiences": {
        "label": "Pengalaman", "plural": "Pengalaman Kerja", "order": "start_date DESC",
        "columns": ["role", "company", "start_date", "end_date"],
        "fields": [
            {"name": "role", "label": "Posisi", "type": "text", "required": True, "max": 80},
            {"name": "company", "label": "Perusahaan / Instansi", "type": "text", "required": True, "max": 80},
            {"name": "start_date", "label": "Mulai", "type": "month", "required": True},
            {"name": "end_date", "label": "Selesai", "type": "month", "required": False,
             "hint": "Kosongkan bila masih berjalan"},
            {"name": "description", "label": "Deskripsi", "type": "textarea", "required": False, "max": 600},
        ],
    },
    "projects": {
        "label": "Proyek", "plural": "Proyek", "order": "id DESC",
        "columns": ["title", "tech", "url"],
        "fields": [
            {"name": "title", "label": "Judul proyek", "type": "text", "required": True, "max": 80},
            {"name": "description", "label": "Deskripsi", "type": "textarea", "required": True, "max": 600},
            {"name": "tech", "label": "Teknologi", "type": "text", "required": False, "max": 120,
             "hint": "Pisahkan dengan koma"},
            {"name": "url", "label": "Link demo", "type": "url", "required": False, "max": 200},
            {"name": "repo_url", "label": "Link repositori", "type": "url", "required": False, "max": 200},
        ],
    },
    "education": {
        "label": "Pendidikan", "plural": "Riwayat Pendidikan", "order": "start_year DESC",
        "columns": ["degree", "school", "start_year", "end_year"],
        "fields": [
            {"name": "degree", "label": "Jurusan / Jenjang", "type": "text", "required": True, "max": 100},
            {"name": "school", "label": "Sekolah / Universitas", "type": "text", "required": True, "max": 100},
            {"name": "start_year", "label": "Tahun masuk", "type": "number", "required": True,
             "min": 1950, "max": 2100},
            {"name": "end_year", "label": "Tahun lulus", "type": "number", "required": False,
             "min": 1950, "max": 2100, "hint": "Kosongkan bila masih berjalan"},
            {"name": "description", "label": "Keterangan", "type": "textarea", "required": False, "max": 400},
        ],
    },
}

PROFILE_FIELDS = [
    {"name": "name", "label": "Nama lengkap", "type": "text", "required": True, "max": 80},
    {"name": "title", "label": "Profesi / gelar singkat", "type": "text", "required": True, "max": 80},
    {"name": "tagline", "label": "Kalimat pembuka", "type": "text", "required": False, "max": 160},
    {"name": "about", "label": "Tentang saya", "type": "textarea", "required": True, "max": 1200},
    {"name": "email", "label": "Email", "type": "email", "required": True, "max": 120},
    {"name": "phone", "label": "Nomor telepon", "type": "tel", "required": False, "max": 20},
    {"name": "location", "label": "Lokasi", "type": "text", "required": False, "max": 80},
    {"name": "github", "label": "GitHub", "type": "url", "required": False, "max": 200},
    {"name": "linkedin", "label": "LinkedIn", "type": "url", "required": False, "max": 200},
    {"name": "instagram", "label": "Instagram", "type": "url", "required": False, "max": 200},
]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{6,20}$")


# ------------------------------------------------------------------ validasi
def validate(fields, form):
    """Kembalikan (data, errors). Semua input dibersihkan dan dicek di server."""
    data, errors = {}, {}
    for f in fields:
        name, label = f["name"], f["label"]
        raw = (form.get(name) or "").strip()
        if not raw:
            if f.get("required"):
                errors[name] = f"{label} wajib diisi."
            data[name] = None
            continue
        t = f["type"]
        if t == "number":
            try:
                val = int(raw)
            except ValueError:
                errors[name] = f"{label} harus berupa angka bulat."
                continue
            if "min" in f and val < f["min"] or "max" in f and val > f["max"]:
                errors[name] = f"{label} harus antara {f['min']} dan {f['max']}."
                continue
            data[name] = val
            continue
        if "max" in f and len(raw) > f["max"]:
            errors[name] = f"{label} maksimal {f['max']} karakter."
            continue
        if t == "email" and not EMAIL_RE.match(raw):
            errors[name] = "Format email tidak valid."
        elif t == "tel" and not PHONE_RE.match(raw):
            errors[name] = "Nomor telepon tidak valid."
        elif t == "month" and not MONTH_RE.match(raw):
            errors[name] = f"{label} harus berformat TTTT-BB (contoh 2025-07)."
        elif t == "url":
            p = urlparse(raw)
            if p.scheme not in ("http", "https") or not p.netloc:
                errors[name] = f"{label} harus diawali http:// atau https://"
        data[name] = raw
    # aturan antar-field
    if "start_date" in data and data.get("end_date") and data.get("start_date") \
            and "start_date" not in errors and "end_date" not in errors \
            and data["end_date"] < data["start_date"]:
        errors["end_date"] = "Tanggal selesai tidak boleh sebelum tanggal mulai."
    if data.get("start_year") and data.get("end_year") \
            and "end_year" not in errors and data["end_year"] < data["start_year"]:
        errors["end_year"] = "Tahun lulus tidak boleh sebelum tahun masuk."
    return data, errors


# ---------------------------------------------------------------- keamanan
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def csrf_protect():
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
            abort(400, "Token keamanan tidak valid. Muat ulang halaman lalu coba lagi.")


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not session.get("user_id"):
            flash("Silakan login terlebih dahulu.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*a, **kw)
    return wrapped


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    return resp


def format_month(value):
    names = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    if not value:
        return "Sekarang"
    y, m = value.split("-")
    return f"{names[int(m) - 1]} {y}"


app.jinja_env.filters["month"] = format_month
app.jinja_env.filters["split_csv"] = lambda s: [x.strip() for x in (s or "").split(",") if x.strip()]


# ------------------------------------------------------------ halaman publik
@app.route("/")
def index():
    db = database.get_db()
    ctx = {
        "profile": db.execute("SELECT * FROM profile WHERE id = 1").fetchone(),
        "experiences": db.execute("SELECT * FROM experiences ORDER BY start_date DESC").fetchall(),
        "projects": db.execute("SELECT * FROM projects ORDER BY id DESC").fetchall(),
        "education": db.execute("SELECT * FROM education ORDER BY start_year DESC").fetchall(),
    }
    skills = db.execute("SELECT * FROM skills ORDER BY category, level DESC").fetchall()
    grouped = {}
    for s in skills:
        grouped.setdefault(s["category"], []).append(s)
    ctx["skill_groups"] = grouped
    ctx["skills"] = skills
    return render_template("index.html", **ctx)


@app.post("/kontak")
def contact():
    data, errors = validate([
        {"name": "name", "label": "Nama", "type": "text", "required": True, "max": 80},
        {"name": "email", "label": "Email", "type": "email", "required": True, "max": 120},
        {"name": "message", "label": "Pesan", "type": "textarea", "required": True, "max": 1000},
    ], request.form)
    if errors:
        flash(" ".join(errors.values()), "error")
    else:
        d = database.get_db()
        d.execute("INSERT INTO messages (name, email, message) VALUES (?,?,?)",
                  (data["name"], data["email"], data["message"]))
        d.commit()
        flash("Pesan terkirim. Terima kasih!", "success")
    return redirect(url_for("index") + "#kontak")


# --------------------------------------------------------------- autentikasi
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = database.get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//")
                            else url_for("dashboard"))
        flash("Username atau password salah.", "error")
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    flash("Anda sudah keluar.", "success")
    return redirect(url_for("index"))


# --------------------------------------------------------------------- admin
@app.route("/admin")
@login_required
def dashboard():
    db = database.get_db()
    counts = {k: db.execute(f"SELECT COUNT(*) FROM {k}").fetchone()[0] for k in SECTIONS}
    counts["messages"] = db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    return render_template("admin/dashboard.html", counts=counts, sections=SECTIONS)


@app.route("/admin/profil", methods=["GET", "POST"])
@login_required
def edit_profile():
    db = database.get_db()
    current = dict(db.execute("SELECT * FROM profile WHERE id = 1").fetchone())
    values, errors = current, {}
    if request.method == "POST":
        values, errors = validate(PROFILE_FIELDS, request.form)
        photo = request.files.get("photo")
        new_photo = current.get("photo")
        if photo and photo.filename:
            ext = photo.filename.rsplit(".", 1)[-1].lower() if "." in photo.filename else ""
            if ext not in ALLOWED_EXT:
                errors["photo"] = "Foto harus berformat PNG, JPG, atau WEBP."
            else:
                new_photo = f"{uuid.uuid4().hex}.{ext}"
        if not errors:
            if new_photo != current.get("photo"):
                os.makedirs(UPLOAD_DIR, exist_ok=True)
                photo.save(os.path.join(UPLOAD_DIR, secure_filename(new_photo)))
                old = current.get("photo")
                if old and os.path.exists(os.path.join(UPLOAD_DIR, old)):
                    os.remove(os.path.join(UPLOAD_DIR, old))
            cols = [f["name"] for f in PROFILE_FIELDS]
            db.execute(f"UPDATE profile SET {', '.join(c + ' = ?' for c in cols)}, photo = ? WHERE id = 1",
                       [values[c] for c in cols] + [new_photo])
            db.commit()
            flash("Profil berhasil diperbarui.", "success")
            return redirect(url_for("edit_profile"))
        values["photo"] = current.get("photo")
    return render_template("admin/profile.html", fields=PROFILE_FIELDS, values=values, errors=errors)


def get_section(key):
    if key not in SECTIONS:
        abort(404)
    return SECTIONS[key]


@app.route("/admin/<section>")
@login_required
def list_items(section):
    cfg = get_section(section)
    rows = database.get_db().execute(f"SELECT * FROM {section} ORDER BY {cfg['order']}").fetchall()
    return render_template("admin/list.html", section=section, cfg=cfg, rows=rows)


@app.route("/admin/<section>/tambah", methods=["GET", "POST"])
@login_required
def create_item(section):
    cfg = get_section(section)
    values, errors = {}, {}
    if request.method == "POST":
        values, errors = validate(cfg["fields"], request.form)
        if not errors:
            cols = [f["name"] for f in cfg["fields"]]
            db = database.get_db()
            db.execute(f"INSERT INTO {section} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                       [values[c] for c in cols])
            db.commit()
            flash(f"{cfg['label']} berhasil ditambahkan.", "success")
            return redirect(url_for("list_items", section=section))
    return render_template("admin/form.html", section=section, cfg=cfg, values=values,
                           errors=errors, editing=False)


@app.route("/admin/<section>/<int:item_id>/ubah", methods=["GET", "POST"])
@login_required
def update_item(section, item_id):
    cfg = get_section(section)
    db = database.get_db()
    row = db.execute(f"SELECT * FROM {section} WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        abort(404)
    values, errors = dict(row), {}
    if request.method == "POST":
        values, errors = validate(cfg["fields"], request.form)
        if not errors:
            cols = [f["name"] for f in cfg["fields"]]
            db.execute(f"UPDATE {section} SET {', '.join(c + ' = ?' for c in cols)} WHERE id = ?",
                       [values[c] for c in cols] + [item_id])
            db.commit()
            flash(f"{cfg['label']} berhasil diperbarui.", "success")
            return redirect(url_for("list_items", section=section))
    return render_template("admin/form.html", section=section, cfg=cfg, values=values,
                           errors=errors, editing=True)


@app.post("/admin/<section>/<int:item_id>/hapus")
@login_required
def delete_item(section, item_id):
    cfg = get_section(section)
    db = database.get_db()
    cur = db.execute(f"DELETE FROM {section} WHERE id = ?", (item_id,))
    db.commit()
    flash(f"{cfg['label']} berhasil dihapus." if cur.rowcount else "Data tidak ditemukan.",
          "success" if cur.rowcount else "error")
    return redirect(url_for("list_items", section=section))


@app.route("/admin/pesan")
@login_required
def messages():
    rows = database.get_db().execute("SELECT * FROM messages ORDER BY id DESC").fetchall()
    return render_template("admin/messages.html", rows=rows)


@app.post("/admin/pesan/<int:msg_id>/hapus")
@login_required
def delete_message(msg_id):
    db = database.get_db()
    db.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
    db.commit()
    flash("Pesan dihapus.", "success")
    return redirect(url_for("messages"))


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, text="Halaman tidak ditemukan."), 404


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, text=getattr(e, "description", "Permintaan tidak valid.")), 400


@app.errorhandler(413)
def too_large(_e):
    return render_template("error.html", code=413, text="Ukuran file maksimal 2 MB."), 413


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=int(os.environ.get("PORT", 5000)))