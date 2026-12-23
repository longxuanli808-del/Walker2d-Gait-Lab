"""Post-hoc checks on held-out starts. Read-only with respect to original records."""
from pathlib import Path
from statistics import mean
import json, hashlib, csv
import numpy as np
here=Path(__file__).resolve().parent
out=here.parents[2]/'outputs/Train5080'/'Phase4E9'
runs=[('4E.8',here.parent/'p4e8/archive/results/p4e08'),('4E.9',here/'archive/results/p4e09')]
columns=[
 ('landing_bw','Landing load (body weights)',1,3),
 ('post_speed','Speed (m/s)',1,3),
 ('step_hz','Alternating steps per second',1,3),
 ('placement_m','Foot separation at landing (cm)',100,2),
 ('unloaded','Time without effective support (%)',100,3),
 ('tilt_deg','Mean absolute torso tilt (degrees)',1,2),
 ('left_load','Left foot impulse share (%)',100,2),
 ('step_asym','Step asymmetry (%)',100,3),
 ('clear_l','Left swing clearance (cm)',100,2),
 ('clear_r','Right swing clearance (cm)',100,2),
 ('drag_l_s','Longest left drag (ms)',1000,2),
 ('drag_r_s','Longest right drag (ms)',1000,2),
 ('slip_fraction','Sustained loaded slip (%)',100,2),
 ('heel_cm','Loaded heel clearance (cm)',1,2)]
arms=('Source','U','H')
def dataset(folder,tag):
    return {row['start']:row for row in json.loads((folder/'diagnostics'/('s47401-'+tag+'-hold.scores.json')).read_bytes())['episodes']}
def summary(label,folder):
    ds=[dataset(folder,k) for k in ('heel0-0S','heel0-2000000S','heel1-2000000S')]
    ids=sorted(ds[0])
    assert len(ids)==20 and all(sorted(d)==ids for d in ds)
    assert all(len({d[k]['initial_hash'] for d in ds})==1 for k in ids)
    def ok(k):
        if not all(d[k]['gait'] for d in ds):return False
        x=[d[k]['post_speed'] for d in ds]
        return max(x)-min(x)<=.2
    shared=[k for k in ids if ok(k)]
    lines=[f'## {label} · Held-out starts {ids[0]}–{ids[-1]}','',
           '| Trial count | Source | U | H |','|---|---:|---:|---:|']
    for title,fn in [('Walking checks passed',lambda r:r['gait']),('Early termination',lambda r:not r['full']),('Full trial, walking checks failed',lambda r:r['full'] and not r['gait'])]:
        lines.append('| '+title+' | '+' | '.join(f'{sum(fn(r) for r in d.values())}/20' for d in ds)+' |')
    for title,key in [('Rapid short steps','fast_short'),('Hard landings','hard_landing'),('Persistent toe support','symptom')]:
        fields=[]
        for d in ds:
            good=[r for r in d.values() if r['gait']]
            fields.append(f'{sum(r[key] for r in good)}/{len(good)}' if good else 'Unscored')
        lines.append('| '+title+' among walks | '+' | '.join(fields)+' |')
    lines+=['',f'All three policies passed at comparable speeds on {len(shared)} of the 20 starts.']
    if not shared:return lines+['']
    lines+=['','| Mean on these same starts | Source | U | H | H minus U |','|---|---:|---:|---:|---:|']
    for key,title,scale,dec in columns:
        a,b,c=[mean(scale*d[k][key] for k in shared) for d in ds]
        lines.append(f'| {title} | {a:.{dec}f} | {b:.{dec}f} | {c:.{dec}f} | {c-b:+.{dec}f} |')
    for key,title in [('landing_bw','lower landing load'),('post_speed','lower speed')]:
        count=sum(ds[2][k][key]<ds[1][k][key] for k in shared)
        lines+=['',f'H had {title} than U on {count} of {len(shared)} matched starts.']
    lines+=['','Common starts are '+', '.join(map(str,shared))+'.','']
    return lines
def verify_control():
    lines=['## Repetition of the unchanged control','']
    f1,f2=[x for _,x in runs]
    match=0
    for n in [0,512000,1024000,1536000,2000000]:
        tag=f's47401-heel0-{n}S'
        with np.load(f1/'diagnostics'/(tag+'.npz'),allow_pickle=False) as a,np.load(f2/'diagnostics'/(tag+'.npz'),allow_pickle=False) as b:
            assert set(a.files)==set(b.files) and len(a.files)==100
            match+=sum(all(np.array_equal(a[k+str(s)],b[k+str(s)]) for k in 'fpvar') for s in range(481000,481020))
    lines += [f'On the same 20 development starts across the source and four checkpoints, {match} of 100 control trajectories matched exactly between runs in recorded positions, velocities, forces, actions and environment returns. This checks the repeatability of one fixed seed. It does not test other training seeds.','']
    return lines
def main():
    lines=['# Walker2d · Secondary gait measures','',
     'This descriptive analysis uses the three policies at the same starting states within each run. Source is the C model at 8M. U and H each trained for 2M more steps. U kept the original reward. H added the heel intervention. H minus U describes the difference after equal training budgets. A positive or negative difference alone does not establish improvement.','',
     'Every start counts in the walking pass rate. Continuous measures use only starts where all three policies passed and the speed range was at most 0.20 m/s. Group means use unrounded per-episode measurements over the final seven seconds. The two rounds use different held-out starts. Compare H with its own U within each round.','']
    for label,folder in runs:
        if (folder/'queue.json').is_file():lines+=summary(label,folder)
    if runs[1][1].is_dir():lines+=verify_control()
    lines+=['## Definitions','',
        'Landing load is the lower empirical 90th percentile across alternating contacts of the peak 20 ms average force during the first 80 ms of loading. A hard landing exceeds four body weights. Foot separation is the median horizontal lead at alternating landings. The support measure uses the debounced force threshold and is not a direct flight sensor. Left impulse share sums normal forces across the scored portion. Heel clearance uses the modeled rear endpoint during foot loading. These indicators describe simulated behavior.','']
    (out/'Secondary-Gait-Measures.md').write_text('\n'.join(lines),encoding='utf-8')
if __name__=='__main__':main()
