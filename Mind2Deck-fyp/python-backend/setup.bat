@echo off
REM Mind2Deck AI Backend Setup Script for Windows

echo.
echo ========================================
echo Mind2Deck - AI Backend Setup
echo ========================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

echo [1/4] Python found: 
python --version
echo.

REM Create virtual environment
echo [2/4] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo Error: Failed to create virtual environment
    pause
    exit /b 1
)
echo Virtual environment created: .\venv
echo.

REM Activate virtual environment
echo [3/4] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment
    pause
    exit /b 1
)
echo Virtual environment activated
echo.

REM Install dependencies
echo [4/4] Installing dependencies from requirements.txt...
echo This will take a few minutes (downloading torch, transformers, etc.)...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo To start the service:
echo   1. Run: venv\Scripts\activate.bat
echo   2. Run: python ai_service.py
echo.
echo The service will:
echo   - Download the SmolLM3-3B model on first run (~7GB)
echo   - Listen on http://127.0.0.1:5000
echo   - Display available endpoints
echo.
echo The C# project will call this service to generate presentation content.
echo.
pause
