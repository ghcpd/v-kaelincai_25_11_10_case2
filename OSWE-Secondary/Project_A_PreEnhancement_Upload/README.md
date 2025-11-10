# Project A — Pre-Enhancement (Baseline)

This project demonstrates the baseline behavior: the upload page shows only a vague "正在上传..." message while uploading.

Quick start:

- Setup: ./setup.sh
- Run tests: ./run_tests.sh

Files:
- `src/main.py`: FastAPI server and baseline client HTML
- `data/test_data.json`: structured test cases
- `mocks/filegen.py`: test file generator
- `tests/`: pytest + Playwright tests
- `results/`: produced `results_pre.json` after test run
- `logs/`: logs
