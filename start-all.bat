@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   CareFlow OS - Launching Full Local Stack
echo ============================================================

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop is not running. Start Docker Desktop first.
    pause
    exit /b 1
)

echo [1/3] Starting PostgreSQL & n8n via Docker Compose...
docker compose up -d
if errorlevel 1 (
    pause
    exit /b 1
)

echo [2/3] Launching FastAPI Backend window (Port 8010)...
start "CareFlow FastAPI Backend" cmd /k "%~dp0start-backend.bat"

echo [3/3] Launching Next.js Frontend window (Port 3000)...
start "CareFlow Next.js Frontend" cmd /k "%~dp0start-frontend.bat"

echo.
echo All services launched:
echo   - Live Operations Dashboard : http://localhost:3000/dashboard
echo   - System Hub                : http://localhost:3000
echo   - FastAPI Swagger Docs      : http://127.0.0.1:8010/docs
echo   - n8n Workflow Studio       : http://localhost:5678
echo.
pause
