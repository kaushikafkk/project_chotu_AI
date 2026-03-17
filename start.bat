@echo off
echo.
echo   CHOTU - Local Autonomous AI Software Engineer
echo   ================================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ from python.org
    pause
    exit /b 1
)
echo [1/4] Python found

:: Create venv
if not exist "venv" (
    python -m venv venv
    echo [2/4] Created virtual environment
) else (
    echo [2/4] Virtual environment exists
)

:: Activate and install
call venv\Scripts\activate.bat
echo [3/4] Installing dependencies...
pip install --quiet -r requirements.txt
pip install --quiet -e .

:: Init
echo [4/4] Initializing CHOTU...
chotu init

echo.
echo ============================================
echo   CHOTU ready!
echo ============================================
echo.
echo   Activate:  venv\Scripts\activate
echo   Status:    chotu status
echo   Index:     chotu index C:\path\to\project
echo   Ask:       chotu ask "add a health endpoint"
echo   Dashboard: chotu serve
echo.
pause
