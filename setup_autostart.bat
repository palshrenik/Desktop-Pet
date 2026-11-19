@echo off
setlocal enabledelayedexpansion
title Desktop Pet - Enable Autostart

cd /d "%~dp0"
echo Registering Desktop Pet to start with Windows...

if exist "%~dp0dist\DesktopPet\DesktopPet.exe" (
    set "TARGET_CMD=\"%~dp0dist\DesktopPet\DesktopPet.exe\""
) else (
    set "TARGET_CMD=\"%~dp0run.bat\""
)

reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "DesktopPet" /t REG_SZ /d "!TARGET_CMD!" /f >nul

if errorlevel 0 (
    echo [SUCCESS] Desktop Pet will now start automatically whenever your laptop boots or opens!
) else (
    echo [ERROR] Failed to write startup registry entry.
)

pause
