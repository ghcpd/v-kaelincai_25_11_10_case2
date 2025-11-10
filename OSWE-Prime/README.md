# Upload Progress Enhancement Evaluation

This repository contains two self-contained projects demonstrating a baseline (vague) upload UI and an enhanced UI that shows accurate percent progress and final success/failure states.

Run the full experiment with:

    bash run_all.sh

This will set up both projects, run tests, and generate `compare_report.md` and results under `results/`.

Thresholds:
- Percent error tolerance: <=2% (used to evaluate accuracy)
- UI update latency: target <=200ms (client responds to SSE updates in realtime)

Limitations:
- Network throttling is simulated by the server using query params like `drop_after_percent` and `corrupt` for deterministic tests. Real-world network simulation may differ.
- E2E tests use Playwright headless Chromium and assume a POSIX shell environment for scripts.
