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
LOG_FILE = ROOT / 'logs' / 'log_post.txt'
LOG_FILE.parent.mkdir(exist_ok=True)


def start_server():
    p = subprocess.Popen(['uvicorn', 'src.main:app', '--port', '8001'], cwd=str(ROOT))
    time.sleep(1)
    return p


def stop_server(proc):
    proc.terminate()
    try:
        proc.wait(timeout=2)
    except Exception:
        proc.kill()


def run_case(browser, case):
    import importlib.util
    spec = importlib.util.spec_from_file_location('filegen', str(ROOT / 'mocks' / 'filegen.py'))
    fg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fg)
    make_file = fg.make_file

    fname = f"{case['name']}.bin"
    size = case.get('file_size', 100000)
    if case.get('scale_to_real', False):
        size = min(size, 5000000)
    path = make_file(fname, size)

    url = 'http://127.0.0.1:8001/'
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
    page.set_input_files('#file', path)
    page.click('#upload')
    start = time.time()
    while time.time() - start < 60:
        try:
            text = page.inner_text('#status')
            except Exception:
                text = ''
        ts = time.time()
        barStyle = None
        try:
            barStyle = page.eval_on_selector('#bar', 'e => e.style.width')
            except Exception:
                pass
        results['samples'].append({'time': ts, 'text': text, 'bar': barStyle})
        if text and ('success' in text.lower() or 'failure' in text.lower() or 'retrying' in text.lower()):
            results['final'] = {'time': ts, 'text': text, 'bar': barStyle}
                try:
                    page.screenshot(path=str(RESULTS_DIR / f"{case['name']}_final.png"))
                except Exception:
                    pass
                break
    time.sleep(0.05)

    if results['final'] and 'success' in results['final']['text'].lower():
        resp = requests.get(f"http://127.0.0.1:8001/uploads/{fname}")
        if resp.status_code == 200:
            results['server'] = resp.json()
    context.close()
    return results


def test_post_enhancement_uploads():
    p = start_server()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            results = []
            for case in DATA:
                r = run_case(browser, case)
                # analyze monotonicity of percent values
                percent_values = []
                for s in r['samples']:
                    if s['bar']:
                        try:
                            percent_values.append(int(s['bar'].strip('%')))
                        except Exception:
                            pass
                # check monotonic non-decreasing
                ok_monotonic = all(x<=y for x,y in zip(percent_values, percent_values[1:]))
                r['metrics'] = {'percent_samples': percent_values, 'monotonic': ok_monotonic}
                # compute average UI update delta
                deltas = [j-i for i,j in zip(r['metrics']['percent_samples'], r['metrics']['percent_samples'][1:])] if len(r['metrics']['percent_samples'])>1 else []
                # produce approximate UI update latency in seconds using timestamps
                times = [s['time'] for s in r['samples'] if s['bar']]
                intervals = [j-i for i,j in zip(times, times[1:])] if len(times)>1 else []
                avg_ui_latency = sum(intervals)/len(intervals) if intervals else None
                r['metrics']['avg_ui_latency'] = avg_ui_latency
                results.append(r)
            out = RESULTS_DIR / 'results_post.json'
            out.write_text(json.dumps(results, indent=2))
            LOG_FILE.write_text('Run completed')
            # assert expectations roughly
            for case, r in zip(DATA, results):
                expected = case['expect']
                if expected['status'] == 'success':
                    # require monotonic percent and final success
                    assert r['final'] and 'success' in r['final']['text'].lower()
                    assert r['metrics']['monotonic']
                    # confirm final server size equals original file size if available
                    if 'server' in r:
                        server_size = r['server'].get('size')
                        if server_size:
                            assert server_size == min(case.get('file_size'), 5000000) if case.get('scale_to_real', False) else server_size == case.get('file_size')
                else:
                    assert r['final'] is not None
    finally:
        stop_server(p)
