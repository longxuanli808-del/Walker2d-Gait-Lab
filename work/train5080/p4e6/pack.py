"""Create a self-contained offline number audit and validate its outputs in a new directory."""
from pathlib import Path
import json, zipfile, hashlib, subprocess, tempfile, sys
here=Path(__file__).resolve().parent
root=here/'archive'
dest=here.parents[2]/'outputs/Train5080/Phase4E6'
final=dest/'Phase4E6-Records.zip'
tmp=final.with_suffix('.part')
sha=lambda data:hashlib.sha256(data).hexdigest()
files={}
for m in here.glob('fetched-*.json'):
    for name,ch in json.loads(m.read_bytes()).items():
        src=(root/name).resolve()
        assert src.is_relative_to(root) and src.is_file() and sha(src.read_bytes())==ch
        files[name]=src.read_bytes()
assert len(files)==119,len(files)
for f in ['test_measures.py','rebuild.py','audit_motion.py','audit_intervals.py']:
    files[f]=(here/f).read_bytes()
files['verify.py']=b"""from pathlib import Path
import hashlib, subprocess, sys
home=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Run without optimization')
for row in (home/'SHA256SUMS').read_text().splitlines():
    want,name=row.split('  ',1)
    p=(home/name).resolve()
    assert p.is_relative_to(home) and hashlib.sha256(p.read_bytes()).hexdigest()==want, name
for cmd in [['test_measures.py'],['rebuild.py','results/p4e06','rebuilt']]:
    subprocess.run([sys.executable,'-B',*cmd],check=True,cwd=home)
sys.path.insert(0,str(home/'training/p4e06'))
import audit_motion
audit_motion.main(home/'results/p4e06',home/'rebuilt')
for f in (home/'reports').rglob('*'):
    if f.is_file() and f.name!='Findings.md':
        assert (home/'rebuilt'/f.relative_to(home/'reports')).read_bytes()==f.read_bytes(),f
print('All report tables and motion checks reproduced.')
"""
files['README.md']=b"""# Phase 4E.6 | Walker2d reward repair

Start with [Findings](reports/Findings.md) and the [study design](reports/Protocol.json).
The archive holds training code, configuration, checkpoints, normalization statistics, metrics, episode arrays, and the evaluation scripts. Two R0 models were reused. Only relevant source files and configuration from the original runs are included.

Extract into a new directory and run `python -B verify.py` with Python 3.11+ and NumPy from its root. The script checks member hashes, runs synthetic tests, scores raw trajectories again, and compares generated reports with the archived originals. It does not train or use the network. Numeric formatting can vary across NumPy versions. The Windows package lock describes the original training environment. It is not required to audit these results.

The two randomized review pages are stored separately. No human ratings have been assigned.
"""
for rel in ['Phase4E6-Report.md','Protocol.json','Phase4E6-Episodes.csv','Phase4E6-Checks.csv','Phase4E6-Pairs.csv','Phase4E6-Compute.csv','MotionAudit/Audit.csv','MotionAudit/Audit.md','MotionAudit/Intervals.csv','MotionAudit/Intervals.md']:
    files['reports/'+rel]=(dest/rel).read_bytes()
files['reports/Findings.md']=(here/'findings.md').read_bytes()
files['SHA256SUMS']=''.join(sha(data)+'  '+name+'\n' for name,data in sorted(files.items())).encode()
with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    for name,data in sorted(files.items()):z.writestr(name,data)
with tempfile.TemporaryDirectory() as p,zipfile.ZipFile(tmp) as z:
    assert set(z.namelist())==set(files) and z.testzip() is None
    z.extractall(p)
    subprocess.run([sys.executable,'-B','verify.py'],check=True,cwd=p)
tmp.replace(final)
(dest/'Findings.md').write_bytes(files['reports/Findings.md'])
(dest/'Phase4E6-Records.sha256').write_text(sha(final.read_bytes())+'  '+final.name+'\n')
print('Rebuilt and verified',len(files),'members',final.stat().st_size,'bytes')

