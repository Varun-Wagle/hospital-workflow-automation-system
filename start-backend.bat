@echo off
setlocal
cd /d "%~dp0backend"

echo ============================================================
echo   CareFlow OS - Starting FastAPI Backend (Port 8010)
echo ============================================================

if not exist "..\.env" (
    if exist "..\.env.example" (
        copy /Y "..\.env.example" "..\.env" >nul
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment in backend\.venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create Python venv. Ensure Python 3.11+ is on PATH.
        pause
        exit /b 1
    )
    echo Installing backend dependencies ...
    ".venv\Scripts\pip.exe" install --upgrade pip
    ".venv\Scripts\pip.exe" install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Dependency installation failed.
        pause
        exit /b 1
    )
)

echo Starting Uvicorn at http://127.0.0.1:8010 (Docs: http://127.0.0.1:8010/docs)
".venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8010 --reload
if errorlevel 1 (
    echo [ERROR] Backend exited unexpectedly.
    pause
    exit /b 1
)
