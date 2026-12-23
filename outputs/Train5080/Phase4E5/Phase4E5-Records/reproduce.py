"""Run from an extracted Phase 4E.5 archive. Requires Python and NumPy."""
from pathlib import Path
import hashlib, subprocess, sys, shutil
def check(*cmd):
    subprocess.run([sys.executable,'-B',*cmd],check=True)
for line in Path('SHA256SUMS').read_text().splitlines():
    h,file=line.split('  ',1)
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h,file
check('test_measures.py')
check('rebuild.py','results/p4e05','report')
check('onset.py','.','report')
check('summary_page.py','report')
d=Path('report/Checkpoint-diagnostic')
d.mkdir(exist_ok=True)
for f in ('Traces.zip','Design.json'):
    shutil.copyfile(Path('supplement')/f,d/f)
check('compare_checkpoints.py','.',str(d))
print('Primary and common-start results are in report/.')
