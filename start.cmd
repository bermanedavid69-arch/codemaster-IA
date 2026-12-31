@echo off
setlocal
cd /d "%~dp0"

if exist ".env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do (
    if not "%%A"=="" set "%%A=%%B"
  )
)

if "%CODEMASTER_HOST%"=="" set "CODEMASTER_HOST=127.0.0.1"
if "%CODEMASTER_PORT%"=="" set "CODEMASTER_PORT=8000"

python -m uvicorn main:app --app-dir engine --host "%CODEMASTER_HOST%" --port "%CODEMASTER_PORT%"
