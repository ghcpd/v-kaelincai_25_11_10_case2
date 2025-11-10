@echo off
REM Test runner for Project B Post-Enhancement (Windows)

setlocal enabledelayedexpansion

echo Running Project B (Post-Enhancement) Tests...

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Start server in background
echo Starting Post-Enhancement server on port 5001...
start "Post-Enhancement Server" python src\app_post.py

REM Wait for server to start
timeout /t 2 /nobreak

REM Run tests
echo Running test suite...
cd tests
python test_post_upload.py
set TEST_RESULT=!ERRORLEVEL!
cd ..

REM Stop server (user can close the window)
echo.
echo Test run complete. Close the server window manually.
echo Results saved to results\results_post.json
pause

exit /b !TEST_RESULT!
