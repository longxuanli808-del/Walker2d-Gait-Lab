"""Compute per-trial contact checks for frozen policies on common diagnostic starts."""
import hashlib,csv,io,json,sys,statistics,zipfile
from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent
path=home.parents[2]/'outputs/Train5080/Phase4E5/Checkpoint-diagnostic'
root=home/'archive'
if len(sys.argv)>1:
    root=Path(sys.argv[1]).resolve()
    path=Path(sys.argv[2]).resolve()
frozen=root/'training/p4e05'
record=root/'results/p4e05'
lock=json.loads((record/'locked.json').read_bytes())
for k,v in lock['files'].items():assert hashlib.sha256((frozen/k).read_bytes()).hexdigest()==v
sys.path.insert(0,str(frozen))
import protocol as p, detector, stride
design=json.loads((path/'Design.json').read_bytes())
assert design['models']==[[47401,2000000],[48401,2000000]]
assert design['starts']==list(range(450000,450020)) and design['arms']==['cadence0','cadence1']
assert not set(design['starts']).intersection(start for trial in p.plan for start in p.starts(*trial))
with zipfile.ZipFile(path/'Traces.zip') as z:
    table=['# Checkpoint diagnostic | Common starts','','This secondary test replays already fitted policies on 20 new common starts. It uses exactly the locked walking and cadence checks. It is excluded from all advancement decisions. The training budget is 2M steps per arm for each seed. A difference between seeds is descriptive. Two fits cannot establish its frequency.','','| Seed | Budget | KL stop | Full | Walks | Rapid short steps / walks | Speed in full trials (m/s) | Unsupported share in full trials |','|---|---|---|---:|---:|---:|---:|---:|']
    trials=[]
    initial=None
    for seed,n in design['models']:
        for arm in design['arms']:
            setting='off' if arm=='cadence0' else 'on'
            name=f's{seed}-{arm}-{n//1000000}M'
            meta=json.loads(z.read(name+'.json'))
            assert meta['starts']==design['starts'] and meta['train_seed']==seed
            key=arm+'-'+str(seed)
            checkpoints=json.loads((record/key/'checkpoints.json').read_bytes())
            assert meta['checkpoint']==next(m for m in checkpoints if m['steps']==n)
            data=z.read(name+'.npz')
            assert hashlib.sha256(data).hexdigest()==meta['sha256']
            rows=detector.score(meta,io.BytesIO(data))
            assert [r['start'] for r in rows]==design['starts']
            initials=[r['initial_hash'] for r in rows]
            if initial is None:initial=initials
            assert initials==initial and len(set(initials))==20
            with np.load(io.BytesIO(data),allow_pickle=False) as buf:
                for row in rows:
                    a=str(row['start'])
                    p.inspect_walk(row,buf['p'+a],buf['f'+a],'cadence')
                    assert (row['symptom'] is not None)==row['gait']
                    x,_=stride._kinematics(buf['p'+a].astype('f8'))
                    sep=float(np.abs(x[:,0]-x[:,1]).max())*100
                    trials.append(dict(label=name,seed=seed,arm=setting,max_separation_cm=sep,**row))
            good=[r for r in rows if r['gait']]
            full=[r for r in rows if r['full']]
            hits=f"{sum(r['symptom'] for r in good)}/{len(good)}" if good else '—'
            speed=f"{statistics.mean(r['post_speed'] for r in full):.3f}" if full else '—'
            airborne=f"{statistics.mean(r['unloaded'] for r in full)*100:.2f}%" if full else '—'
            table.append(f"| {seed} | {n//1000000}M | {setting} | {len(full)}/20 | {len(good)}/20 | {hits} | {speed} | {airborne} |")
            print(table[-1])
    assert len(trials)==80
    table+=['','Each row describes one model evaluated repeatedly. The same 20 initial position and velocity hashes were verified across all four rows. Complete trials include walking failures. The symptom is unassessable without a walking pass.','','[Trial data](Episodes.csv) · [Diagnostic plan](Design.json) · [Recorded states, actions and force data](Traces.zip) · [Primary results](../Phase4E5-Report.md)','']
    with (path/'Episodes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in trials for k in r)))
        w.writeheader();w.writerows(trials)
    (path/'Report.md').write_text('\n'.join(table),encoding='utf8')

