@echo off
echo ========================================
echo Solar Panel Training Tool
echo ========================================
echo.
echo Loading application...
echo (This may take 10-30 seconds on first run)
echo.

REM Prevent multiple instances
title SolarPanelTrainingTool
tasklist /FI "WINDOWTITLE eq SolarPanelTrainingTool" /FI "PID ne %PID%" 2>NUL | find /I "cmd.exe" >NUL
if not errorlevel 1 (
    echo Application is already running!
    timeout /t 3
    exit /b 0
)

REM Set working directory to script location
pushd "%~dp0"

REM Check if venv311 exists (GPU version)
if exist "%~dp0..\venv311\Scripts\python.exe" (
    echo Using GPU-enabled Python [venv311]
    "%~dp0..\venv311\Scripts\python.exe" app.py
) else (
    echo Using system Python
    python app.py
)

if errorlevel 1 (
    echo.
    echo ========================================
    echo ERROR: Application failed to start
    echo ========================================
    pause
)

popd
