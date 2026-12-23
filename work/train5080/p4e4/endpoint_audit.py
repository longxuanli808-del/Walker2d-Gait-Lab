"""Supplementary breakdown of endpoint terminations. Does not alter gait scoring."""
import csv, json, hashlib, statistics as st
from pathlib import Path
import numpy as np

home=Path(__file__).resolve().parent
out=home.parents[2]/'outputs/Train5080/Phase4E4'
raw=home/'archive/results/p4e04'
with (out/'Phase4E4-Episodes.csv').open() as h:
    trials=list(csv.DictReader(h))
records=[]
table=[]
for seed in (47401,48401):
    for arm in ('R0','R1'):
        base=f's{seed}-cadence{arm[-1]}-2M'
        src=raw/'diagnostics'/base
        meta=json.loads(src.with_suffix('.json').read_bytes())
        assert hashlib.sha256(src.with_suffix('.npz').read_bytes()).hexdigest()==meta['sha256']
        rs=[r for r in trials if int(r['seed'])==seed and r['arm']==arm]
        assert len(rs)==20 and [int(r['start']) for r in rs]==meta['starts']
        with np.load(src.with_suffix('.npz'),allow_pickle=False) as data:
            group=[]
            for r in rs:
                q=data['p'+r['start']]
                assert len(q)==int(r['steps'])+1 and np.isclose((len(q)-1)*0.008,float(r['seconds']))
                z,theta=map(float,q[-1,1:3])
                low=z<=.8
                high=z>=2.
                tilt=abs(theta)>=1.
                assert (low or high or tilt)==(r['terminated']=='True')
                assert (r['full']=='True')==(len(q)==1001 and not (low or high or tilt))
                sample=dict(seed=seed,arm=arm,start=r['start'],seconds=r['seconds'],full=r['full'],walk=r['gait'],
                            symptom=r['symptom'],root_z_m=z,angle_rad=theta,low_height=low,high_height=high,angle_limit=tilt)
                records.append(sample)
                group.append(sample)
        nfull=sum(x['full']=='True' for x in group)
        nwalk=sum(x['walk']=='True' for x in group)
        hit=sum(x['symptom']=='True' for x in group)
        assert sum(x['symptom']!='' for x in group)==nwalk
        median=st.median(float(x['seconds']) for x in group)
        event=f'{hit}/{nwalk}' if nwalk else '—'
        flags=[sum(x[k] for x in group) for k in ('low_height','high_height','angle_limit')]
        line=f'| {seed} | {arm} | {median:.3f} | {nfull}/20 | {nwalk}/20 | {event} | {flags[0]} | {flags[1]} | {flags[2]} |'
        table.append(line)
        print(line)
assert len(records)==len(trials)==80
with (out/'Termination.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(records[0]))
    w.writeheader()
    w.writerows(records)
(out/'Termination.md').write_text('\n'.join([
'# Episode completion and termination','',
'This secondary check uses the last recorded pose of every primary evaluation, including early terminations. The fitted models are unchanged. Each row summarizes 20 resets of one model at 2M steps. Duration includes all 20 trials. The event denominator includes only trials that pass every walking check. A dash means that no trial qualified for event scoring.','',
'| Seed | Arm | Median time (s) | Reached 8 s | Walking | Rapid short steps / walks | Low z | High z | Angle limit |',
'|---|---|---:|---:|---:|---:|---:|---:|---:|', *table,'',
'The installed Walker2d-v5 environment requires root height strictly between 0.8 and 2.0 m and torso angle strictly between −1 and +1 radian. Each control step lasts 0.008 s. A complete trial lasts 1,000 steps. Terminal height and angle flags can overlap. The flags reproduced every recorded termination. They describe how the episode ended. They do not explain what the policy learned or which training setting caused the behavior.','',
'[Terminal states](Termination.csv) · [Walking and event scores](Phase4E4-Episodes.csv) · [Primary report](Phase4E4-Report.md)','']),encoding='utf8')
