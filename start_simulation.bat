@echo off
setlocal EnableExtensions

rem Always run from this script's folder
cd /d "%~dp0"

echo ========================================
echo Stadium Evacuation Simulation Launcher
echo ========================================
echo.

echo Checking if Python is installed...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

echo Python found! Version:
python --version

echo.
echo Creating virtual environment...
if not exist ".venv" (
    echo Creating new virtual environment...
    python -m venv .venv
) else (
    echo Virtual environment already exists
)

echo.
echo Activating virtual environment...
call ".venv\Scripts\activate.bat"

echo.
echo Installing/updating requirements...
python -m pip install --upgrade pip

if exist requirements.txt (
    python -m pip install -r requirements.txt
) else (
    echo WARNING: requirements.txt not found, skipping.
)

echo.
echo ========================================
echo Requirements installed successfully!
echo ========================================
echo.
echo Starting Flask Web Interface...
echo Flask will start on port 5000
echo.
echo Press any key to start the simulation...
pause >nul

echo.
echo Starting Web Interface (Flask - Port 5000)...
echo Flask will start on port 5000
echo.
python run_flask.py

echo.
echo Press any key to exit...
pause >nul
endlocal
