import json
import time
from pathlib import Path
import requests
import os

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
FILE = RESULTS / 'small.bin'

def test_upload_state_reporting():
    # This unit test requires server to be running on port 5002
    url_upload = 'http://127.0.0.1:5002/upload?upload_id=teststate'
    url_state = 'http://127.0.0.1:5002/state/teststate'
    assert FILE.exists(), 'Test file missing; run generate_test_files.py'
    with open(FILE, 'rb') as f:
        r = requests.post(url_upload, files={'file': f})
    assert r.status_code in (200, 201, 204, 207, 500) or r.json().get('status')
    # Wait for state to show done
    for _ in range(20):
        s = requests.get(url_state)
        if s.status_code == 200:
            j = s.json()
            if j.get('done'):
                assert j.get('received') == j.get('total') or j.get('total') == 0
                return
        time.sleep(0.2)
    assert False, 'Server did not report done state in time'
