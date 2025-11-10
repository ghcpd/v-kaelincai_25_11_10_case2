Test Scenario & Description

We test a file upload UI enhancement. The baseline shows only a vague "Uploading..." loader. The enhancement replaces it with a percent-based progress bar and explicit success/failure state.

Input/Output format (client test action): JSON
{
  "action": "upload",
  "file": "large.bin",
  "size": 104857600,
  "network": "2Mbps"
}

Expected events produced by tests (example):
- Periodic progress events: {"progress": 42}
- Final payload for success: {"status": "success", "url": "/uploads/large.bin"}
- Final payload for failure: {"status": "failure", "error": "network_timeout"}

Acceptance criteria
- Percent updates are monotonic and correspond to bytes transferred; percent error tolerance ≤ 2%.
- UI shows final "Success" or "Failure" and stores the file on server when successful.
- Latency from event->UI update < 200ms measured by Playwright samples.

Test cases and data are in `test_data.json` and executed by `run_all.sh`.
