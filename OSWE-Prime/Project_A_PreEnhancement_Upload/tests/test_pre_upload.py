import json
import os
import time
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
RESULTS = ROOT / 'results'
RESULTS.mkdir(exist_ok=True)

def load_test_cases():
    with open(DATA / 'test_data.json') as f:
        return json.load(f)

def path_to_file(case):
    # Our generate_test_files writes to results/ relative to project
    return str(RESULTS / case['file'])

def ensure_files():
    gen = DATA / 'generate_test_files.py'
    subprocess.check_call(['python', str(gen)])

def run_case(case, server_url='http://127.0.0.1:5001'):
    simulate_params = ''
    net = case.get('network', {})
    if net.get('drop_after_percent'):
        simulate_params += f'?drop_after_percent={net.get("drop_after_percent")}'
    if net.get('corrupt_chunk'):
        simulate_params += ('&' if simulate_params else '?') + 'corrupt=1'

    page_url = server_url + simulate_params
    file_path = path_to_file(case)
    print('Running', case['id'], 'file', file_path, 'page', page_url)

    results = {'id': case['id'], 'events': [], 'final': None}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(page_url)
        page.set_input_files('#file', file_path)
        # Start
        page.click('#upload')
        # Poll for status updates until final
        start = time.time()
        while True:
            hist = page.evaluate('window.__status_history') or []
            results['events'] = hist
            # Save a screenshot at the midpoint if it exists
            if hist and len(hist) > 1 and len(hist) % 2 == 0:
                page.screenshot(path=str(RESULTS / f"{case['id']}_mid.png"))
            if hist and hist[-1]['status'].lower().startswith('upload') and 'completed' in hist[-1]['status'].lower():
                results['final'] = hist[-1]
                break
            if hist and hist[-1]['status'].lower().startswith('upload failed'):
                results['final'] = hist[-1]
                break
            if time.time() - start > 60:
                results['final'] = {'status':'timeout'}
                break
            time.sleep(0.1)
        page.screenshot(path=str(RESULTS / f"{case['id']}_final.png"))
        browser.close()
    return results

def test_baseline_all():
    ensure_files()
    cases = load_test_cases()
    all_results = []
    for c in cases:
        r = run_case(c)
        all_results.append(r)
        # Basic assert: final exists
        assert r['final'] is not None
    with open(RESULTS / 'results_pre.json', 'w') as f:
        json.dump(all_results, f, indent=2)

if __name__ == '__main__':
    test_baseline_all()
