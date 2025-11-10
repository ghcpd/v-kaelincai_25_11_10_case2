#!/usr/bin/env bash
set -euo pipefail
# This script sets up environment, starts the Flask server, runs tests, and collects artifacts.
export PYTHONUNBUFFERED=1
source .venv/bin/activate
mkdir -p logs results
rm -f logs/log_pre.txt results/results_pre.json
# Start server in background
python src/server.py > logs/log_pre.txt 2>&1 &
SERVER_PID=$!
echo "Server started with PID: $SERVER_PID"
sleep 1
# Run tests
pytest -q tests/test_pre_upload.py --tb=short || true
# Gather results
kill $SERVER_PID || true
echo "Run completed. Logs in logs/log_pre.txt; results in results/results_pre.json"
