import requests
import json
import os
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATA = os.path.join(ROOT, 'data', 'test_data.json')
RESULTS_DIR = os.path.join(ROOT, 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

def load_cases():
    with open(DATA,'r') as f:
        return json.load(f)

def simulate_upload(server_url, file_path, case):
    # Naive client - baseline does not track progress
    start = time.time()
    with open(file_path, 'rb') as f:
        r = requests.post(server_url + '/upload', files={'file': ('sample.bin', f)})
    end = time.time()
    return {
        'status_code': r.status_code,
        'response': r.text,
        'duration': end - start
    }

def test_all():
    cases = load_cases()
    out = []
    for c in cases:
        size = c['file_size']
        sample = os.path.join(os.path.dirname(DATA),'samples', c['id']+'.bin')
        # generate sample
        from src.file_gen import generate
        generate(sample, size)
        res = simulate_upload('http://127.0.0.1:8000', sample, c)
        out.append({'id': c['id'], 'case': c, 'result': res})
    with open(os.path.join(RESULTS_DIR,'results_pre.json'),'w') as f:
        json.dump(out, f, indent=2)

if __name__ == '__main__':
    test_all()
