@echo off
REM Setup script for Project B Post-Enhancement (Windows)

setlocal enabledelayedexpansion

echo Setting up Project B (Post-Enhancement Upload)...

REM Create virtual environment if not exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "results" mkdir results
if not exist "data\uploads" mkdir data\uploads

echo Setup complete! To run tests, execute: run_tests.bat
pause
