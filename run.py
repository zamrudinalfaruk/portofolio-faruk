"""Jalankan aplikasi: python run.py  (atau tombol Run di VS Code)."""
from app import app

if __name__ == "__main__":
    print("Buka http://127.0.0.1:5000  |  Dasbor: /admin  (admin / admin123)")
    app.run(host="127.0.0.1", port=5000, debug=True)
