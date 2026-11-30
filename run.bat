@echo off
cd /d "%~dp0"
if not exist venv (
    echo Membuat virtual environment...
    python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt
echo.
echo Buka http://127.0.0.1:5000  (admin: admin / admin123)
python run.py
pause
