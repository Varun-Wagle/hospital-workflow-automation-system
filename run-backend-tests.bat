@echo off
setlocal
cd /d "%~dp0backend"

echo ============================================================
echo   CareFlow OS - Running Backend Integration Tests (pytest)
echo ============================================================

if not exist ".venv\Scripts\pytest.exe" (
    echo [ERROR] Virtual environment not found at backend\.venv.
    echo Run start-backend.bat first or create the venv and install requirements.txt.
    pause
    exit /b 1
)

".venv\Scripts\pytest.exe" -v
set EXIT_CODE=%errorlevel%

echo.
if "%EXIT_CODE%"=="0" (
    echo [OK] All backend integration tests passed.
) else (
    echo [FAIL] Some tests failed - exit code %EXIT_CODE%.
)
if not defined NO_PAUSE pause
exit /b %EXIT_CODE%
