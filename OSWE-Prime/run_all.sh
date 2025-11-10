#!/usr/bin/env bash
set -euo pipefail

echo "Setting up Project A (Pre-Enhancement)"
pushd Project_A_PreEnhancement_Upload
bash setup.sh
bash run_tests.sh
popd

echo "Setting up Project B (Post-Enhancement)"
pushd Project_B_PostEnhancement_Upload
bash setup.sh
bash run_tests.sh
popd

echo "Collecting results and generating report..."
mkdir -p results
cp Project_A_PreEnhancement_Upload/results/results_pre.json results/ || true
cp Project_A_PreEnhancement_Upload/logs/log_pre.txt results/log_pre.txt || true
cp Project_B_PostEnhancement_Upload/results/results_post.json results/ || true
cp Project_B_PostEnhancement_Upload/logs/log_post.txt results/log_post.txt || true
python tools/generate_compare_report.py

echo "Run complete. See compare_report.md and results/ for details."
