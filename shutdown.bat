@echo off
setlocal enabledelayedexpansion
title Desktop Pet - Shutdown

echo ============================================================
echo               DESKTOP PET - SHUTDOWN
echo ============================================================
echo.
echo [DesktopPet] Stopping running Desktop Pet processes...

:: 1. Terminate compiled standalone binary if running
taskkill /F /IM DesktopPet.exe >nul 2>&1

:: 2. Terminate background pythonw/python instances running main.py
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -match 'python') -and ($_.CommandLine -match 'main\.py|tools[\\/]launch\.py') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1

echo [DesktopPet] All Desktop Pet processes have been completely stopped.
echo.
ping 127.0.0.1 -n 2 >nul
exit /b 0
