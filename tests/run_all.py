"""Run every test file; exit 1 if any FAIL line, page error or crash."""
import subprocess, sys, re
from pathlib import Path
here = Path(__file__).resolve().parent
files = sys.argv[1:] or ['test_core.py','test_flows.py','test_view_modes.py','test_lease_billing.py','test_lease_lifecycle.py','test_parking.py','test_planner.py','test_visual.py','test_mobile.py']
bad = 0
for f in files:
    p = subprocess.run([sys.executable, str(here / f)], capture_output=True, text=True, timeout=600)
    out = p.stdout + p.stderr
    n_pass = out.count('\nPASS ') + out.startswith('PASS ')
    fails = [l for l in out.splitlines() if l.startswith('FAIL') or l.startswith('ERR') or re.match(r'^\w* ?err(or)?s \[.+\]', l)]
    crashed = p.returncode != 0 or 'Traceback' in out
    status = 'ok' if not fails and not crashed else 'FAILED'
    print(f'{f:28} {status:7} {n_pass} pass')
    for l in fails[:8]: print('   ', l)
    if crashed: print('   ', '\n    '.join(out.strip().splitlines()[-4:]))
    bad += status != 'ok'
sys.exit(1 if bad else 0)
