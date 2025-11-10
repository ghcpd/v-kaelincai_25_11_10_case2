@echo off
setlocal
echo Starting Project A Pre-Enhancement tests
REM start server in background
start /b python src/server.py > logs/log_pre.txt 2>&1
timeout /t 2 >nul
echo Running tests
python -m pytest -q tests/test_pre_upload.py
echo Tests done
echo Results in results/results_pre.json
echo Server logs in logs/log_pre.txt
endlocal
