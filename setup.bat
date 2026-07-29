@echo off
REM TCF Travel AI - Windows Setup Script
REM Run this as Administrator for full functionality

color 0A
title TCF Travel AI System - Setup

echo.
echo ============================================
echo  TCF Travel AI System - Windows Setup
echo ============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://www.python.org
    pause
    exit /b 1
)

echo [1/6] Python version check
python --version
echo.

REM Create virtual environment
echo [2/6] Creating Python virtual environment...
if not exist "venv" (
    python -m venv venv
    echo Virtual environment created
) else (
    echo Virtual environment already exists
)
call venv\Scripts\activate.bat
echo.

REM Upgrade pip
echo [3/6] Upgrading pip...
python -m pip install --upgrade pip setuptools wheel
echo.

REM Install dependencies
echo [4/6] Installing Python dependencies...
pip install -r requirements.txt
echo.

REM Setup for Windows-specific packages
echo [5/6] Setting up pywin32 for Outlook integration...
python Scripts/pywin32_postinstall.py >nul 2>&1
if errorlevel 1 (
    echo WARNING: pywin32 post-install failed. You may need to run this as Administrator.
    echo Try: python Scripts\pywin32_postinstall.py
) else (
    echo pywin32 configured successfully
)
echo.

REM Create .env file
echo [6/6] Creating .env configuration file...
if not exist ".env" (
    copy .env.example .env
    echo .env file created. Please edit it with your API keys
    echo Opening .env in Notepad...
    start notepad .env
) else (
    echo .env already exists
)
echo.

echo ============================================
echo Setup Complete!
echo ============================================
echo.
echo Next steps:
echo 1. Edit .env with your API keys:
echo    - ANTHROPIC_API_KEY (from https://console.anthropic.com)
echo    - AVIATIONSTACK_API_KEY (from https://aviationstack.com)
echo    - WHATSAPP_API_KEY (CallMeBot API)
echo    - TEAMS_WEBHOOK_URL (from Teams channel)
echo    - SMTP credentials (for email notifications)
echo.
echo 2. Start backend:
echo    python backend/main.py
echo.
echo 3. Start local agent (in another terminal):
echo    python agents/local_agent.py
echo.
echo 4. Start frontend (in another terminal):
echo    cd frontend
echo    npm install
echo    npm start
echo.
echo 5. Access dashboard:
echo    http://localhost:3000
echo.
pause
