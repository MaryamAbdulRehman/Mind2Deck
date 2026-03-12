@echo off
REM ============================================
REM Mind2Deck - Python Backend Setup Script
REM ============================================

echo ========================================
echo Mind2Deck - Setup Python Backend
echo ========================================
echo.

REM Change to python-backend directory
cd /d python-backend

echo [1/4] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/
    pause
    exit /b 1
)
python --version
echo ✅ Python found
echo.

echo [2/4] Creating virtual environment...
if exist venv (
    echo ⚠️  Virtual environment already exists
) else (
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Failed to create virtual environment
        pause
        exit /b 1
    )
    echo ✅ Virtual environment created
)
echo.

echo [3/4] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Failed to activate virtual environment
    pause
    exit /b 1
)
echo ✅ Virtual environment activated
echo.

echo [4/4] Installing dependencies...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)
echo ✅ Dependencies installed
echo.

echo ========================================
echo Setup complete!
echo ========================================
echo.
echo To start the Python backend service:
echo   python ai_service.py
echo.
echo Make sure to set HuggingFace token:
echo   set HF_TOKEN=your_token_here
echo.
pause
