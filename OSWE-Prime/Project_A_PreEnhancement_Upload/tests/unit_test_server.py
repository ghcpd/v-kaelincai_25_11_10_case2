import json
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
FILE = RESULTS / 'small.bin'

def test_upload_returns_success():
    url_upload = 'http://127.0.0.1:5001/upload'
    assert FILE.exists(), 'Test file missing; run generate_test_files.py'
    with open(FILE, 'rb') as f:
        r = requests.post(url_upload, files={'file': f})
    assert r.status_code == 200
    j = r.json()
    assert j.get('status') == 'success'
