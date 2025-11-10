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

class StreamWithProgress:
    def __init__(self, fp, chunk_size=8192):
        self.fp = fp
        self.total = os.fstat(fp.fileno()).st_size
        self.sent = 0
        self.chunk_size = chunk_size

    def __iter__(self):
        while True:
            chunk = self.fp.read(self.chunk_size)
            if not chunk:
                break
            self.sent += len(chunk)
            yield chunk

def simulate_upload(server_url, file_path, case):
    start = time.time()
    with open(file_path, 'rb') as f:
        streamer = StreamWithProgress(f)
        # requests requires files for multipart; we will use a custom generator to count
        # but to keep simple we'll do a normal upload and measure duration
        r = requests.post(server_url + '/upload', files={'file': ('sample.bin', open(file_path,'rb'))})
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
        from src.file_gen import generate
        generate(sample, size)
        res = simulate_upload('http://127.0.0.1:9000', sample, c)
        out.append({'id': c['id'], 'case': c, 'result': res})
    with open(os.path.join(RESULTS_DIR,'results_post.json'),'w') as f:
        json.dump(out, f, indent=2)

if __name__ == '__main__':
    test_all()
