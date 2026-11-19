@echo off
title Desktop Pet - Disable Autostart

cd /d "%~dp0"
echo Removing Desktop Pet from Windows startup...

reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "DesktopPet" /f >nul 2>&1

echo [SUCCESS] Desktop Pet auto-start has been removed from Windows startup.
pause
