"""Koneksi database SQLite dan skema tabel."""
import os
import shutil
import sqlite3
from flask import g
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get("DATABASE_PATH") or ("/tmp/portfolio.db" if os.environ.get("VERCEL") else os.path.join(BASE_DIR, "instance", "portfolio.db"))

# Di Vercel: salin database bawaan dari repo ke /tmp supaya isinya tidak kosong
if os.environ.get("VERCEL"):
    _bundled = os.path.join(BASE_DIR, "instance", "portfolio.db")
    if os.path.exists(_bundled) and not os.path.exists(DB_PATH):
        shutil.copyfile(_bundled, DB_PATH)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT, title TEXT, tagline TEXT, about TEXT,
    email TEXT, phone TEXT, location TEXT, photo TEXT,
    github TEXT, linkedin TEXT, instagram TEXT
);
CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, category TEXT NOT NULL, level INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS experiences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL, role TEXT NOT NULL,
    start_date TEXT NOT NULL, end_date TEXT, description TEXT
);
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, description TEXT NOT NULL,
    tech TEXT, url TEXT, repo_url TEXT
);
CREATE TABLE IF NOT EXISTS education (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school TEXT NOT NULL, degree TEXT NOT NULL,
    start_year INTEGER NOT NULL, end_year INTEGER, description TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, email TEXT NOT NULL, message TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Buat tabel + isi data awal bila masih kosong."""
    db = get_db()
    db.executescript(SCHEMA)
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password = os.environ.get("ADMIN_PASSWORD", "admin123")
        db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                   (username, generate_password_hash(password)))
    if db.execute("SELECT COUNT(*) FROM profile").fetchone()[0] == 0:
        db.execute(
            """INSERT INTO profile (id, name, title, tagline, about, email, phone, location,
               github, linkedin, instagram) VALUES (1,?,?,?,?,?,?,?,?,?,?)""",
            ("Nama Lengkap Anda", "Web Developer",
             "Membangun aplikasi web yang rapi, cepat, dan mudah dipakai.",
             "Mahasiswa yang gemar membangun aplikasi web dengan Python. "
             "Edit teks ini lewat dasbor admin pada menu Profil.",
             "email@contoh.com", "081234567890", "Yogyakarta, Indonesia",
             "https://github.com/", "https://linkedin.com/", ""))
        db.executemany("INSERT INTO skills (name, category, level) VALUES (?,?,?)",
                       [("Python", "Backend", 85), ("Flask", "Backend", 80),
                        ("SQL", "Backend", 70), ("HTML & CSS", "Frontend", 85),
                        ("JavaScript", "Frontend", 70), ("Git", "Tools", 75)])
        db.execute("INSERT INTO experiences (company, role, start_date, end_date, description) VALUES (?,?,?,?,?)",
                   ("Contoh Perusahaan", "Web Developer Intern", "2025-07", "2025-12",
                    "Mengembangkan fitur dan memperbaiki bug pada aplikasi internal."))
        db.execute("INSERT INTO projects (title, description, tech, url, repo_url) VALUES (?,?,?,?,?)",
                   ("Portofolio Dinamis", "Website portofolio dengan dasbor admin untuk mengelola isi.",
                    "Python, Flask, SQLite", "", "https://github.com/"))
        db.execute("INSERT INTO education (school, degree, start_year, end_year, description) VALUES (?,?,?,?,?)",
                   ("Nama Universitas", "S1 Teknik Informatika", 2023, None, "Sedang menempuh studi."))
    db.commit()
