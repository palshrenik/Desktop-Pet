@echo off
setlocal enabledelayedexpansion
title Desktop Pet - Launcher

echo ============================================================
echo           DESKTOP PET - MINI BULLDOZER
echo ============================================================
echo.

:: Check for shutdown / stop argument
if /i "%1"=="shutdown" (
    call "%~dp0shutdown.bat"
    exit /b 0
)
if /i "%1"=="stop" (
    call "%~dp0shutdown.bat"
    exit /b 0
)

:: 1. Launch pre-compiled standalone executable if available
if exist "%~dp0dist\DesktopPet\DesktopPet.exe" (
    echo [DesktopPet] Launching compiled standalone executable...
    start "" "%~dp0dist\DesktopPet\DesktopPet.exe"
    exit /b 0
)

:: 2. Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python was not found on your system!
        echo Please download and install Python from: https://www.python.org/downloads/
        echo Make sure to check "Add Python to PATH" during installation.
        echo.
        pause
        exit /b 1
    ) else (
        set "PY_CMD=py"
    )
) else (
    set "PY_CMD=python"
)

:: 3. Setup virtual environment if missing
if not exist "%~dp0.venv\Scripts\python.exe" (
    echo [DesktopPet] First-time setup: Creating Python virtual environment (.venv)...
    cd /d "%~dp0"
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [DesktopPet] Installing required packages...
    "%~dp0.venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
    "%~dp0.venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies from requirements.txt.
        pause
        exit /b 1
    )
    echo [DesktopPet] Generating high-resolution sprite frames...
    "%~dp0.venv\Scripts\python.exe" tools\generate_assets.py
)

:: 4. Start Desktop Pet silently in the background
echo [DesktopPet] Starting Desktop Pet...
cd /d "%~dp0"
start "" "%~dp0.venv\Scripts\pythonw.exe" "main.py"
exit /b 0
