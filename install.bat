@echo off
setlocal enabledelayedexpansion
title Desktop Pet - Setup & Installer

echo ============================================================
echo           DESKTOP PET - SETUP & INSTALLER
echo ============================================================
echo.

cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python is not installed or not in system PATH!
        echo Please download and install Python from: https://www.python.org/downloads/
        echo (Remember to check "Add Python to PATH" during installation)
        echo.
        pause
        exit /b 1
    ) else (
        set "PY_CMD=py"
    )
) else (
    set "PY_CMD=python"
)

echo [1/5] Setting up Python virtual environment (.venv)...
if not exist ".venv\Scripts\python.exe" (
    %PY_CMD% -m venv .venv
)

echo [2/5] Installing dependencies from requirements.txt...
.venv\Scripts\python.exe -m pip install --upgrade pip >nul 2>&1
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Package installation failed. Please check your network connection.
    pause
    exit /b 1
)

echo [3/5] Generating sprite assets and application icons...
.venv\Scripts\python.exe tools\generate_assets.py

echo [4/5] Running verification test suite...
.venv\Scripts\python.exe tests\test_all_stages.py

echo [5/5] Creating Desktop Shortcut...
set "VBS_SCRIPT=%TEMP%\create_desktop_pet_shortcut.vbs"
set "DESKTOP_PATH=%USERPROFILE%\Desktop\Desktop Pet.lnk"
set "TARGET_BAT=%~dp0run.bat"
set "ICON_PATH=%~dp0assets\icons\app_icon.ico"

echo Set oWS = WScript.CreateObject("WScript.Shell") > "%VBS_SCRIPT%"
echo sLinkFile = "%DESKTOP_PATH%" >> "%VBS_SCRIPT%"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%VBS_SCRIPT%"
echo oLink.TargetPath = "%TARGET_BAT%" >> "%VBS_SCRIPT%"
echo oLink.WorkingDirectory = "%~dp0" >> "%VBS_SCRIPT%"
echo oLink.Description = "Desktop Pet - Cute Chibi Bulldozer Companion" >> "%VBS_SCRIPT%"
if exist "%ICON_PATH%" (
    echo oLink.IconLocation = "%ICON_PATH%" >> "%VBS_SCRIPT%"
)
echo oLink.Save >> "%VBS_SCRIPT%"

cscript /nologo "%VBS_SCRIPT%" >nul 2>&1
del "%VBS_SCRIPT%" >nul 2>&1

echo.
echo ============================================================
echo   INSTALLATION COMPLETE!
echo   Desktop shortcut created: "%USERPROFILE%\Desktop\Desktop Pet.lnk"
echo ============================================================
echo.

set /p AUTOSTART="Would you like Desktop Pet to start automatically when your laptop opens / boots? (Y/N, default Y): "
if "%AUTOSTART%"=="" set "AUTOSTART=Y"
if /i "%AUTOSTART%"=="Y" (
    call "%~dp0setup_autostart.bat"
)

echo.
echo Launching Desktop Pet now...
start "" "%~dp0run.bat"
exit /b 0
