@echo off
setlocal
echo Starting Project B Post-Enhancement tests
start /b python src/server.py > logs/log_post.txt 2>&1
timeout /t 2 >nul
echo Running tests
python -m pytest -q tests/test_post_upload.py
echo Tests done
echo Results in results/results_post.json
echo Server logs in logs/log_post.txt
endlocal
