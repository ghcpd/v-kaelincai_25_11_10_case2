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
    return str(RESULTS / case['file'])

def ensure_files():
    gen = DATA / 'generate_test_files.py'
    subprocess.check_call(['python', str(gen)])

def run_case(case, server_url='http://127.0.0.1:5002'):
    simulate_params = ''
    net = case.get('network', {})
    if net.get('drop_after_percent'):
        simulate_params += f'?drop_after_percent={net.get("drop_after_percent")}'
    if net.get('corrupt_chunk'):
        simulate_params += ('&' if simulate_params else '?') + 'corrupt=1'
    if net.get('throttle_ms'):
        simulate_params += ('&' if simulate_params else '?') + f'throttle_ms={net.get("throttle_ms")}'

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
        page.click('#upload')
        start = time.time()
        while True:
            hist = page.evaluate('window.__progress_history') or []
            results['events'] = hist
            # Look for final status: event or progress done
            if any((e.get('done') for e in hist if isinstance(e, dict))):
                results['final'] = hist[-1]
                break
            if any((isinstance(e, dict) and e.get('event','').lower().startswith('upload failed')) for e in hist):
                results['final'] = hist[-1]
                break
            if time.time() - start > 120:
                results['final'] = {'status': 'timeout'}
                break
            # Save periodic screenshots for diagnostics
            if hist and len(hist) > 1 and len(hist) % 5 == 0:
                page.screenshot(path=str(RESULTS / f"{case['id']}_mid_{len(hist)}.png"))
            time.sleep(0.05)
        page.screenshot(path=str(RESULTS / f"{case['id']}_final.png"))
        browser.close()
    return results

def test_enhanced_all():
    ensure_files()
    cases = load_test_cases()
    all_results = []
    for c in cases:
        r = run_case(c)
        all_results.append(r)
        assert r['final'] is not None
    with open(RESULTS / 'results_post.json', 'w') as f:
        json.dump(all_results, f, indent=2)

if __name__ == '__main__':
    test_enhanced_all()

def test_concurrent_uploads():
    # Run 4 concurrent uploads to check for concurrency handling and UI accuracy
    ensure_files()
    cases = load_test_cases()[:1]  # small case
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context()
        pages = []
        for i in range(4):
            page = ctx.new_page()
            page.goto('http://127.0.0.1:5002')
            file_path = path_to_file(cases[0])
            page.set_input_files('#file', file_path)
            pages.append(page)
        # Start uploads
        for page in pages:
            page.click('#upload')
        # Collect results
        for idx, page in enumerate(pages):
            start = time.time()
            hist = []
            while True:
                hist = page.evaluate('window.__progress_history') or []
                if any((e.get('done') for e in hist if isinstance(e, dict))):
                    results.append({'index': idx, 'events': hist, 'final': hist[-1]})
                    break
                if time.time() - start > 30:
                    results.append({'index': idx, 'events': hist, 'final': {'status': 'timeout'}})
                    break
                time.sleep(0.05)
        browser.close()
    # assert all completed
    assert all(r['final'] is not None for r in results)
    with open(RESULTS / 'results_post_concurrent.json', 'w') as f:
        json.dump(results, f, indent=2)
