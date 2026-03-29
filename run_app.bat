@echo off
setlocal enabledelayedexpansion
title Autonomous Tree Detector - Bootloader
cd /d "%~dp0"

echo ==========================================================
echo    🌲 AUTONOMOUS TREE DETECTION PIPELINE LAUNCHER
echo ==========================================================
echo.

:: 1. Force use of .venv if it exists
if exist ".venv\Scripts\python.exe" (
    echo [INFO] Found local virtual environment.
    set "PYTHON_EXE=.venv\Scripts\python.exe"
) else (
    echo [WARNING] No .venv found at !CD!\.venv
    echo [INFO] Checking system Python...
    where python >nul 2>nul
    if %ERRORLEVEL% equ 0 (
        set "PYTHON_EXE=python"
    ) else (
        echo [ERROR] Python not found in system path!
        echo Please install Python and try again.
        pause
        exit /b 1
    )
)

echo [INFO] Using: !PYTHON_EXE!
echo [INFO] Verifying Streamlit installation...

:: 2. Check if streamlit is installed via python -m
"!PYTHON_EXE!" -m streamlit --version >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Streamlit is not installed in the selected Python environment.
    echo [INFO] Attempting to install requirements...
    "!PYTHON_EXE!" -m pip install streamlit deepforest opencv-python matplotlib pandas
    if !ERRORLEVEL! neq 0 (
        echo [ERROR] Package installation failed. Check your internet connection.
        pause
        exit /b 1
    )
)

echo [INFO] Launching Browser Interface...
echo [INFO] Press Ctrl+C to stop the application.
echo.

:: 3. Run Streamlit
"!PYTHON_EXE!" -m streamlit run app.py --server.port 8501 --theme.base "dark"

if !ERRORLEVEL! neq 0 (
    echo.
    echo [FATAL ERROR] The application crashed or failed to start.
    echo [REASON] Exit Code: !ERRORLEVEL!
    pause
)
pause
