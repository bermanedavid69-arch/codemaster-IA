@echo off
setlocal
cd /d "%~dp0engine"

if not defined CODEMASTER_OLLAMA_MODEL set CODEMASTER_OLLAMA_MODEL=qwen2.5:1.5b
if not defined CODEMASTER_HOST set CODEMASTER_HOST=127.0.0.1
if not defined CODEMASTER_PORT set CODEMASTER_PORT=8000

if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Environnement Python introuvable.
    echo Cree-le avec : py -m venv "%~dp0.venv"
    echo Puis installe les dependances avec : "%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
    pause
    exit /b 1
)

"%~dp0.venv\Scripts\python.exe" -m uvicorn main:app --host %CODEMASTER_HOST% --port %CODEMASTER_PORT%
pause
