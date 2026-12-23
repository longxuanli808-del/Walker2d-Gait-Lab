"""Verify an isolated offline reproduction of the Phase 4E.7 tables before releasing a data archive."""
from pathlib import Path
import tempfile,subprocess,sys,zipfile,hashlib,json
home=Path(__file__).resolve().parent
folder=home/'archive'
dest=home.parents[2]/'outputs/Train5080/Phase4E7'
sha=lambda b:hashlib.sha256(b).hexdigest()
verify=r'''"""Recalculate walking and symptom labels without simulation or network access."""
from pathlib import Path
import hashlib,json,sys,tempfile,math
import numpy as np
import report7
if not __debug__:raise RuntimeError("Enable assertions to verify the bundle")
base=Path(__file__).resolve().parent
for row in (base/'SHA256SUMS').read_text().splitlines():
    want,name=row.split('  ',1)
    f=(base/name).resolve()
    assert f.is_relative_to(base) and hashlib.sha256(f.read_bytes()).hexdigest()==want,name
sys.path.insert(0,str(base/'training/p4e07'))
import detector,protocol
protocol.selftest()
def load(path):return json.loads(path.read_bytes())
def same(a,b):
    if isinstance(a,dict):return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if isinstance(a,float):return b is not None and math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-7)
    return a==b
d=base/'results/p4e07'
allpoints=load(d/'results.json').get('history',[])
q=load(d/'queue.json')
if q['status']=='done':
    assert q['completed']==5 and [r['steps'] for r in allpoints]==[2000000*i for i in range(1,6)]
    for i in range(2):
        key='cadence'+str(i)+'-47401'
        info=load(d/key/'summary.json')
        assert info['steps']==10000000 and info['adam_steps']==390650 and info['reloaded']
        assert info['initial']==load(base/'training/p4e07/study.json')['initial']
        for h in load(d/key/'checkpoints.json'):
            for k,ext in [('model','zip'),('norm','pkl')]:
                path=base/'checkpoints/p4e07'/key/f"step-{h['steps']}.{ext}"
                assert hashlib.sha256(path.read_bytes()).hexdigest()==h[k]
        assert all(r['R'+str(i)] for r in allpoints)
total=0
for run in ['p4e06','p4e07']:
    for f in sorted((base/'results'/run/'diagnostics').glob('*.npz')):
        meta=load(f.with_suffix('.json'))
        assert meta['sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
        rows=detector.score(meta,f)
        scores=load(f.with_suffix('.scores.json'))['episodes']
        assert len(rows)==len(scores)==20
        with np.load(f,allow_pickle=False) as z:
            for r,s in zip(rows,scores):
                start=str(r['start'])
                protocol.inspect_walk(r,z['p'+start],z['f'+start],'cadence')
                assert same(r,s),(f.name,start)
                total+=1
if q['status']=='done':assert total==240
with tempfile.TemporaryDirectory() as tmp:
    report7.build(d,Path(tmp))
    for f in Path(tmp).iterdir():
        assert f.read_bytes()==(base/'reports'/f.name).read_bytes(),f.name
print('All tables reproduced.',total,'verified trials including both frozen references.')
'''
def pack(partial):
    status=json.loads((folder/'results/p4e07/queue.json').read_bytes())['status']
    assert partial or status=='done'
    target=home/'tmp-archive.zip' if partial else dest/'Phase4E7-Records.zip'
    tmp=target.with_suffix('.part')
    items={p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob('*') if p.is_file() and p.suffix!='.part' and not p.name.startswith('.')}
    for f in list(dest.glob('Phase4E7-*.csv'))+[dest/'Phase4E7-Report.md',dest/'Protocol.json']:
        items['reports/'+f.name]=f.read_bytes()
    items['verify.py']=verify.encode()
    items['report7.py']=(home/'report7.py').read_bytes()
    items['README.md']=b"""# Phase 4E.7 | Training duration and reward design

[Study design](reports/Protocol.json) and [comparison](reports/Phase4E7-Report.md).

Extract the directory and run `python -B verify.py` with Python 3.11+ and NumPy for a local audit of the recorded trajectories, walking gates and generated result tables. Model and optimizer files are archived for reproducibility. No checkpoint deserialization is required for this audit.

The result directory p4e06 contains the prior baseline and 2M repair reference. In p4e07, the filenames cadence0 and cadence1 designate B and C. Both are candidate repairs. Each training seed is 47401. The older and newer runs share the same evaluation starts. All three comparisons are exploratory, with no independent replication or recurrence test.
"""
    items['SHA256SUMS']=''.join(sha(data)+'  '+k+'\n' for k,data in sorted(items.items())).encode()
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for k,data in sorted(items.items()):z.writestr(k,data)
    with tempfile.TemporaryDirectory() as tmpdir,zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None
        z.extractall(tmpdir)
        subprocess.run([sys.executable,'-B','verify.py'],cwd=tmpdir,check=True)
    if partial:tmp.unlink()
    else:
        tmp.replace(target)
        target.with_suffix('.sha256').write_text(sha(target.read_bytes())+'  '+target.name+'\n')
    print('Verified archive with',len(items),'members.')
if __name__=='__main__':pack('--test' in sys.argv)

