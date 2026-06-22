@echo off
echo ========================================
echo   FamilyFin - Family Expense Tracker
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found. Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Create venv if not exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate and install
echo Installing dependencies...
call venv\Scripts\activate.bat
pip install -r requirements.txt -q

REM Run
echo.
echo ========================================
echo   App running at: http://localhost:5050
echo   Press Ctrl+C to stop
echo ========================================
echo.
python app.py
pause
