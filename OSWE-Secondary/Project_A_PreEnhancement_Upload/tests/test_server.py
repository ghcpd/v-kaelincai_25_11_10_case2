import os
import requests
import subprocess
import time
from pathlib import Path

def start_server():
    p = subprocess.Popen(['uvicorn', 'src.main:app', '--port', '8000'])
    time.sleep(1)
    return p


def stop_server(p):
    p.terminate(); p.wait()


def test_upload_small_file():
    p = start_server()
    try:
        path = Path(__file__).resolve().parent.parent / 'data' / 'small.bin'
        if not path.exists():
            # quick generator
            from mocks.filegen import make_file
            make_file('small.bin', 100000)
        with open(path, 'rb') as f:
            resp = requests.post('http://127.0.0.1:8000/upload', files={'file': f})
        assert resp.status_code == 200
        j = resp.json()
        assert j['status'] == 'success'
    finally:
        stop_server(p)
