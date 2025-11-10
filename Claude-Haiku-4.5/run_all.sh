#!/bin/bash
# Master orchestration script for upload progress enhancement evaluation
# Runs Project A (baseline), Project B (enhanced), and generates comparison report

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "Upload Progress Enhancement Evaluation"
echo "=========================================="
echo ""

# Step 1: Setup Project A
echo "[1/5] Setting up Project A (Pre-Enhancement)..."
cd Project_A_PreEnhancement_Upload
chmod +x setup.sh run_tests.sh
./setup.sh
cd ..
echo "✓ Project A setup complete"
echo ""

# Step 2: Setup Project B
echo "[2/5] Setting up Project B (Post-Enhancement)..."
cd Project_B_PostEnhancement_Upload
chmod +x setup.sh run_tests.sh
./setup.sh
cd ..
echo "✓ Project B setup complete"
echo ""

# Step 3: Run Project A tests
echo "[3/5] Running Project A (Pre-Enhancement) tests..."
cd Project_A_PreEnhancement_Upload
chmod +x run_tests.sh
./run_tests.sh || true
cd ..
echo "✓ Project A tests complete"
echo ""

# Step 4: Run Project B tests
echo "[4/5] Running Project B (Post-Enhancement) tests..."
cd Project_B_PostEnhancement_Upload
chmod +x run_tests.sh
./run_tests.sh || true
cd ..
echo "✓ Project B tests complete"
echo ""

# Step 5: Generate comparison report
echo "[5/5] Generating comparison report..."
python generate_report.py
echo "✓ Comparison report generated"
echo ""

echo "=========================================="
echo "Evaluation Complete!"
echo "=========================================="
echo ""
echo "Results:"
echo "  - Pre-Enhancement tests: Project_A_PreEnhancement_Upload/results/results_pre.json"
echo "  - Post-Enhancement tests: Project_B_PostEnhancement_Upload/results/results_post.json"
echo "  - Comparison report: compare_report.md"
echo "  - Pre-Enhancement logs: Project_A_PreEnhancement_Upload/logs/"
echo "  - Post-Enhancement logs: Project_B_PostEnhancement_Upload/logs/"
echo ""
echo "To view the comparison report:"
echo "  cat compare_report.md"
echo ""
