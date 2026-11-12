@echo off
setlocal
cd /d "%~dp0engine"

if not defined CODEMASTER_OLLAMA_MODEL set CODEMASTER_OLLAMA_MODEL=qwen2.5:1.5b
if not defined CODEMASTER_CODER_MODEL set CODEMASTER_CODER_MODEL=qwen2.5-coder:1.5b
if not defined CODEMASTER_HOST set CODEMASTER_HOST=127.0.0.1
if not defined CODEMASTER_PORT set CODEMASTER_PORT=8000

set "PYTHON_EXE="
if exist "%~dp0engine\.venv\Scripts\python.exe" set "PYTHON_EXE=%~dp0engine\.venv\Scripts\python.exe"
if not defined PYTHON_EXE if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not defined PYTHON_EXE (
    echo Environnement Python introuvable.
    echo Cree-le a la racine avec : py -m venv "%~dp0.venv"
    echo Ou dans engine avec : py -m venv "%~dp0engine\.venv"
    echo Puis installe les dependances avec : python -m pip install -r "%~dp0requirements.txt"
    pause
    exit /b 1
)

"%PYTHON_EXE%" -m uvicorn main:app --host %CODEMASTER_HOST% --port %CODEMASTER_PORT%
pause
