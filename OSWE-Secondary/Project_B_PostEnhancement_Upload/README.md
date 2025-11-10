# Project B — Post-Enhancement (Precise Progress & Status)

This project includes a client that displays an accurate percent progress bar, retries on failure, and explicit success/failure messages.

Quick start:

- Setup: ./setup.sh
- Run tests: ./run_tests.sh

Files:
- `src/main.py`: FastAPI server and enhanced client HTML
- `data/test_data.json`: structured test cases
- `mocks/filegen.py`: test file generator
- `tests/`: pytest + Playwright assertions for monotonic percent and retry
- `results/`: produced `results_post.json` after test run
- `logs/`: logs
