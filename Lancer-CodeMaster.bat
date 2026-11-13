@echo off
setlocal
cd /d "%~dp0"
if not exist "engine\main.py" (
  echo Moteur introuvable dans le dossier engine.
  pause
  exit /b 1
)
python --version >nul 2>&1
if errorlevel 1 (
  echo Python est introuvable. Installe Python 3.10 ou plus recent.
  pause
  exit /b 1
)
python desktop\app.py
if errorlevel 1 pause
