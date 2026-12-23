"""Secondary description of all outcomes using a common time window after reset."""
from pathlib import Path
import csv,sys,json,statistics as st
import numpy as np

base=Path(__file__).resolve().parent
if len(sys.argv)==3:
    root=Path(sys.argv[1])
    out=Path(sys.argv[2])
else:
    root=base/'archive'
    out=base.parents[2]/'outputs/Train5080/Phase4E5'
sys.path.insert(0,str(root/'training/p4e05'))
from stride import _kinematics
data=root/'results/p4e05'
records=list(csv.DictReader((out/'Phase4E5-Episodes.csv').open()))
cases=[]
for e in json.loads((data/'results.json').read_bytes())['results']:
    for idx,arm in enumerate(('off','on')):
        seed=e['seed']
        meta=[x for x in records if int(x['seed'])==seed and x['arm']==arm]
        assert len(meta)==20
        end=json.loads((data/f'cadence{idx}-{seed}/state.json').read_bytes())
        with np.load(data/f'diagnostics/s{seed}-cadence{idx}-2M.npz',allow_pickle=False) as buf:
            for r in meta:
                q=buf['p'+r['start']].astype('f8')
                x,h=_kinematics(q)
                sep=100*np.abs(x[:,0]-x[:,1])
                assert abs(sep.max()-float(r['max_separation_cm']))<1e-6
                result='early' if r['full']=='False' else ('miss' if r['gait']=='False' else ('target' if r['symptom']=='True' else 'walk'))
                cases.append(dict(seed=seed,arm=arm,start=int(r['start']),result=result,
                    seconds=float(r['seconds']),max_first_800ms_cm=float(max(sep[:101])) if len(q)>=101 else None,
                    max_whole_cm=float(max(sep)),end_z_m=float(q[-1,1]),end_angle_rad=float(q[-1,2]),
                    cadence_hz=r['step_hz'],lead_cm=float(r['placement_m'])*100 if r['placement_m'] else None,
                    failed_checks=r['missed'],mean_last100_train_s=end['length']*.008))
with (out/'Start-analysis.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(cases[0]))
    w.writeheader();w.writerows(cases)
lines=['# First 800 ms | Foot separation','',
       'This exploratory check compares the maximum horizontal distance between the foot centers over the same first 100 control steps. All primary episodes are included in the trial data. A trace shorter than 800 ms has no estimate for that window. Duration and final height are from unmodified deterministic evaluations. An early ending can have multiple causes. Foot separation is descriptive only.','',
       '| Seed | KL stop | Outcome | Trials | With 800 ms | Median maximum in 800 ms (cm) | Median maximum across episode (cm) | Median terminal height (m) |',
       '|---|---|---|---:|---:|---:|---:|---:|']
for seed in sorted(set(c['seed'] for c in cases)):
    for arm in ('off','on'):
        for k,meaning in [('target','Walk with target'),('walk','Walk without target'),('miss','Complete, failed checks'),('early','Early termination')]:
            group=[c for c in cases if c['seed']==seed and c['arm']==arm and c['result']==k]
            if not group:continue
            sub=[c['max_first_800ms_cm'] for c in group if c['max_first_800ms_cm'] is not None]
            early=f'{st.median(sub):.2f}' if sub else '—'
            row=f"| {seed} | {arm} | {meaning} | {len(group)} | {len(sub)} | {early} | {st.median(r['max_whole_cm'] for r in group):.2f} | {st.median(r['end_z_m'] for r in group):.3f} |"
            print(row)
            lines.append(row)
lines+=['','The last-100 training mean in the CSV includes episodes sampled during ongoing policy updates. It does not measure the final deterministic policy. Results are stratified by outcome after testing, with no new acceptance criteria.','','[Trial values](Start-analysis.csv) · [Primary report](Phase4E5-Report.md)','']
(out/'Start-analysis.md').write_text('\n'.join(lines),encoding='utf8')
