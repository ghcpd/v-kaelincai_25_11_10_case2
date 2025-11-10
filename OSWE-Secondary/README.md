# Precise Upload Progress Enhancement Experiment

This repository contains two projects to demonstrate replacing a vague "Uploading..." UI with a precise percent progress bar and explicit success/failure behavior.

- Project_A_PreEnhancement_Upload: Baseline behavior showing vague loader and no percent progress.
- Project_B_PostEnhancement_Upload: Improved UI with percent progress, retries, and clearer success/failure states.

Both projects include automated tests, sample file generators, and scripts to run everything end-to-end.

Usage:

1. Install dependencies for both projects (in separate terminals or run scripts):

   cd Project_A_PreEnhancement_Upload; ./setup.sh
   cd Project_B_PostEnhancement_Upload; ./setup.sh

2. Run everything with a single command:

   ./run_all.sh

Notes:
- Browser tests use Playwright; scripts call `playwright install chromium` to set up browsers.
- For large file tests we scale down to 5MB by default to ensure quick runs locally; for stronger fidelity modify `scale_to_real` and generator.
- Results are saved in `results/` and compare report in `compare_report.md`.

Limitations and Caveats
- Test network simulation is implemented server-side by adding delay per read chunk, which is not a perfect simulation of network stacks.
- Client-side progress uses XHR events (accurate on modern browsers when server sends Content-Length in multi-part uploads); there are edge cases when proxies modify bytes.
- This test suite is simplified for reproducibility; it does not guarantee identical behavior on all environments.
