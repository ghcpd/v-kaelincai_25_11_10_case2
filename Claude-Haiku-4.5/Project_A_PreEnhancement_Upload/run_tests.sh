#!/bin/bash
# Test runner for Project A Pre-Enhancement

set -e

echo "Running Project A (Pre-Enhancement) Tests..."

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Start server in background
echo "Starting Pre-Enhancement server on port 5000..."
python src/app_pre.py > logs/server_pre.log 2>&1 &
SERVER_PID=$!

# Wait for server to start
sleep 2

# Run tests
echo "Running test suite..."
cd tests
python test_pre_upload.py 2>&1 | tee ../logs/test_pre.log
TEST_RESULT=${PIPESTATUS[0]}
cd ..

# Stop server
echo "Stopping server..."
kill $SERVER_PID || true
wait $SERVER_PID 2>/dev/null || true

echo "Test run complete."
exit $TEST_RESULT
