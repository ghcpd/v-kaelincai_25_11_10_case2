#!/bin/bash
# Test runner for Project B Post-Enhancement

set -e

echo "Running Project B (Post-Enhancement) Tests..."

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Start server in background
echo "Starting Post-Enhancement server on port 5001..."
python src/app_post.py > logs/server_post.log 2>&1 &
SERVER_PID=$!

# Wait for server to start
sleep 2

# Run tests
echo "Running test suite..."
cd tests
python test_post_upload.py 2>&1 | tee ../logs/test_post.log
TEST_RESULT=${PIPESTATUS[0]}
cd ..

# Stop server
echo "Stopping server..."
kill $SERVER_PID || true
wait $SERVER_PID 2>/dev/null || true

echo "Test run complete."
exit $TEST_RESULT
