#!/usr/bin/env bash
set -e
ROOT=$(pwd)
# Run pre-enhancement tests
cd Project_A_PreEnhancement_Upload
./run_tests.sh
cd $ROOT
# Run post-enhancement tests
cd Project_B_PostEnhancement_Upload
./run_tests.sh
cd $ROOT
# Aggregate results
mkdir -p results
cp Project_A_PreEnhancement_Upload/results/results_pre.json results/
cp Project_B_PostEnhancement_Upload/results/results_post.json results/
python tools/compare_results.py
