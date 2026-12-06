@echo off
setlocal
cd /d "%~dp0frontend"

echo ============================================================
echo   CareFlow OS - Starting Next.js Frontend (Port 3000)
echo ============================================================

if not exist "node_modules" (
    echo Installing frontend npm dependencies ...
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed. Ensure Node.js 20+ is installed.
        pause
        exit /b 1
    )
)

if exist ".next\BUILD_ID" (
    echo Clearing stale production .next cache before starting dev server ...
    rmdir /s /q ".next"
)

echo Starting Next.js at http://localhost:3000
call npm run dev
if errorlevel 1 (
    echo [ERROR] Frontend exited unexpectedly.
    pause
    exit /b 1
)
