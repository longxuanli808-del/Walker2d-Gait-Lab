from pathlib import Path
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
