#!/usr/bin/env bash
set -euo pipefail
export PYTHONUNBUFFERED=1
source .venv/bin/activate
mkdir -p logs results
rm -f logs/log_post.txt results/results_post.json
# Start server in background
python src/server.py > logs/log_post.txt 2>&1 &
SERVER_PID=$!
echo "Server started with PID: $SERVER_PID"
sleep 1
# Run tests
pytest -q tests/test_post_upload.py --tb=short || true
# Gather results
kill $SERVER_PID || true
echo "Run completed. Logs in logs/log_post.txt; results in results/results_post.json"
