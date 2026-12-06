@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   CareFlow OS - Starting PostgreSQL and n8n via Docker
echo ============================================================

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo Created .env from .env.example
    )
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop does not appear to be running.
    echo Please start Docker Desktop and re-run this script.
    pause
    exit /b 1
)

docker compose up -d
if errorlevel 1 (
    echo [ERROR] Failed to start Docker Compose services.
    pause
    exit /b 1
)

echo.
echo [OK] PostgreSQL is listening on 127.0.0.1:5436
echo [OK] n8n Studio is available at http://localhost:5678
echo.
docker compose ps
if not defined NO_PAUSE pause
