"""Recalculate walking and symptom labels without simulation or network access."""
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
