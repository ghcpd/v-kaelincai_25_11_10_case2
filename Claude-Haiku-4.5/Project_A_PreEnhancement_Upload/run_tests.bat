@echo off
REM Test runner for Project A Pre-Enhancement (Windows)

setlocal enabledelayedexpansion

echo Running Project A (Pre-Enhancement) Tests...

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Start server in background
echo Starting Pre-Enhancement server on port 5000...
start "Pre-Enhancement Server" python src\app_pre.py

REM Wait for server to start
timeout /t 2 /nobreak

REM Run tests
echo Running test suite...
cd tests
python test_pre_upload.py
set TEST_RESULT=!ERRORLEVEL!
cd ..

REM Stop server (user can close the window)
echo.
echo Test run complete. Close the server window manually.
echo Results saved to results\results_pre.json
pause

exit /b !TEST_RESULT!
