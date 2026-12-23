"""Compute per-trial contact checks for frozen policies on common diagnostic starts."""
import hashlib,csv,io,json,sys,statistics,zipfile
from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent
path=home.parents[2]/'outputs/Train5080/Phase4E3/Checkpoint-diagnostic'
frozen=home/'archive/training/p4e03'
record=home/'archive/results/p4e03'
lock=json.loads((record/'locked.json').read_bytes())
for k,v in lock['files'].items():assert hashlib.sha256((frozen/k).read_bytes()).hexdigest()==v
sys.path.insert(0,str(frozen))
import protocol as p, detector
design=json.loads((path/'Design.json').read_bytes())
assert not set(design['starts']).intersection(start for trial in p.plan for start in p.starts(*trial))
with zipfile.ZipFile(path/'Traces.zip') as z:
    table=['# Checkpoint diagnostic | Common starts','','This post hoc test replays already fitted policies on 20 new common starts. It uses exactly the locked walking and cadence checks. It is excluded from all advancement decisions. The first two rows for each seed at 2M steps allow a comparison across training seeds. Only seed 38401 has a 4M checkpoint. A difference between seeds is descriptive. Two fits cannot establish its frequency.','','| Seed | Budget | Arm | Full | Walks | Rapid short steps / walks | Speed in full trials (m/s) | Unsupported share in full trials |','|---|---|---|---:|---:|---:|---:|---:|']
    trials=[]
    initial=None
    for seed,n in design['models']:
        for arm in design['arms']:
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
                    trials.append(dict(label=name,**row))
            good=[r for r in rows if r['gait']]
            full=[r for r in rows if r['full']]
            hits=f"{sum(r['symptom'] for r in good)}/{len(good)}" if good else '—'
            speed=f"{statistics.mean(r['post_speed'] for r in full):.3f}" if full else '—'
            airborne=f"{statistics.mean(r['unloaded'] for r in full)*100:.2f}%" if full else '—'
            table.append(f"| {seed} | {n//1000000}M | R{arm[-1]} | {len(full)}/20 | {len(good)}/20 | {hits} | {speed} | {airborne} |")
            print(table[-1])
    assert len(trials)==120
    table+=['','Each row describes one model evaluated repeatedly. The same 20 initial position and velocity hashes were verified across all six rows. Complete trials include walking failures. The symptom is unassessable without a walking pass.','','[Trial data](Episodes.csv) · [Diagnostic plan](Design.json) · [Recorded states, actions and force data](Traces.zip) · [Primary results](../Phase4E3-Report.md)','']
    with (path/'Episodes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in trials for k in r)))
        w.writeheader();w.writerows(trials)
    (path/'Report.md').write_text('\n'.join(table),encoding='utf8')

