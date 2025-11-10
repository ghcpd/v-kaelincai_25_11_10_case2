import json
from pathlib import Path

pre = json.load(open('Project_A_PreEnhancement_Upload/results/results_pre.json'))
post = json.load(open('Project_B_PostEnhancement_Upload/results/results_post.json'))
cases = json.load(open('test_data.json'))
report_lines = []
threshold = 2.0  # percent tolerance for percent mismatch
latency_threshold = 0.2  # seconds - UI update latency

for pc, pr in zip(cases, post):
    case_name = pc['name']
    p = pr
    percent_samples = p.get('metrics', {}).get('percent_samples', [])
    # compute if checkpoints exist
    checkpoints = pc.get('expect', {}).get('min_percent_checkpoints', [])
    check_found = []
    for cp in checkpoints:
        found = any(v >= cp for v in percent_samples)
        check_found.append((cp, found))
    monotonic = p.get('metrics', {}).get('monotonic', False)
    avg_ui_latency = p.get('metrics', {}).get('avg_ui_latency')
    final = p.get('final', {}).get('text')
    report_lines.append(f"Case: {case_name}")
    report_lines.append(f"  Final status: {final}")
    report_lines.append(f"  Monotonic: {monotonic}")
    report_lines.append(f"  Avg UI latency: {avg_ui_latency}")
    report_lines.append(f"  Percent sample count: {len(percent_samples)}")
    for cp, ok in check_found:
        report_lines.append(f"    checkpoint {cp}% present: {ok}")
    s_ok = True
    if checkpoints and not all(ok for _, ok in check_found):
        s_ok = False
    if avg_ui_latency and avg_ui_latency > latency_threshold:
        s_ok = False
    report_lines.append(f"  PASS: {s_ok}")
    report_lines.append('\n')

Path('compare_report.md').write_text('\n'.join(report_lines))
print('Wrote compare_report.md')
