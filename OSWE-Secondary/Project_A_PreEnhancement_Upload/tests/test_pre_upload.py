import os
import json
import time
import subprocess
import requests
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DATA = json.load(open(ROOT / 'data' / 'test_data.json'))
RESULTS_DIR = ROOT / 'results'
RESULTS_DIR.mkdir(exist_ok=True)
LOG_FILE = ROOT / 'logs' / 'log_pre.txt'
LOG_FILE.parent.mkdir(exist_ok=True)


def start_server():
    p = subprocess.Popen(['uvicorn', 'src.main:app', '--port', '8000'], cwd=str(ROOT))
    # wait a bit
    time.sleep(1)
    return p


def stop_server(proc):
    proc.terminate()
    try:
        proc.wait(timeout=2)
    except Exception:
        proc.kill()


def run_case(browser, case):
    # generate file
    # Import filegen by path to avoid Python path issues when running tests
    import importlib.util
    spec = importlib.util.spec_from_file_location('filegen', str(ROOT / 'mocks' / 'filegen.py'))
    fg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fg)
    make_file = fg.make_file
    fname = f"{case['name']}.bin"
    # allow scale_to_real to be false: scale large file down
    size = case.get('file_size', 100000)
    if case.get('scale_to_real', False):
        # to save time locally we'll scale large files to 5MB
        size = min(size, 5_000_000)
    path = make_file(fname, size)

    url = 'http://127.0.0.1:8000/'
    # pass query args for simulation
    q = []
    if case.get('network'):
        nw = case['network']
        if 'delay_ms' in nw:
            q.append(f"delay={nw['delay_ms']}")
        if 'drop_at_bytes' in nw:
            q.append(f"drop_at={nw['drop_at_bytes']}")
        if 'corrupt_at_bytes' in nw:
            q.append(f"corrupt_at={nw['corrupt_at_bytes']}")
    if q:
        url = url + '?' + '&'.join(q)

    results = {'name': case['name'], 'samples': [], 'final': None}

    context = browser.new_context()
    page = context.new_page()
    page.goto(url)
    # attach file
    page.set_input_files('#file', path)
    # click and record samples
    page.click('#upload')
    start = time.time()
    # sample status for up to 60s
    while time.time() - start < 60:
        text = page.inner_text('#status')
        ts = time.time()
        results['samples'].append({'time': ts, 'text': text})
        if 'complete' in text.lower() or 'failed' in text.lower() or 'failure' in text.lower():
            results['final'] = {'time': ts, 'text': text}
            # capture screenshot at final state
            try:
                page.screenshot(path=str(RESULTS_DIR / f"{case['name']}_final.png"))
            except Exception:
                pass
            break
        time.sleep(0.5)

    # if final is success, check server
    if results['final'] and 'complete' in results['final']['text'].lower():
        resp = requests.get(f"http://127.0.0.1:8000/uploads/{fname}")
        if resp.status_code == 200:
            results['server'] = resp.json()
    context.close()
    return results


def test_pre_enhancement_uploads():
    p = start_server()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            results = []
            for case in DATA:
                r = run_case(browser, case)
                results.append(r)
            # write results
            out = RESULTS_DIR / 'results_pre.json'
            out.write_text(json.dumps(results, indent=2))
            # save logs
            LOG_FILE.write_text('Run completed')
            # assert baseline expectations: show vague loader and final states accordingly
            for case, r in zip(DATA, results):
                expected = case['expect']
                if expected['status'] == 'success':
                    assert r['final'] is not None and 'complete' in r['final']['text'].lower()
                else:
                    assert r['final'] is not None and ('failed' in r['final']['text'].lower() or 'failure' in r['final']['text'].lower())
    finally:
        stop_server(p)