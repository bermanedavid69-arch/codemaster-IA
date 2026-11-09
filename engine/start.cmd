@echo off
cd /d "%~dp0"
py -m venv .venv
call .venv\Scripts\activate.bat
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m uvicorn main:app --host 127.0.0.1 --port 8000
