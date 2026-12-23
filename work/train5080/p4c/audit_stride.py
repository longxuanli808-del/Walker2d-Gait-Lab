"""Reevaluate archived endpoint poses and loads without changing any historical verdict."""
import sys, json, csv, hashlib, statistics, collections
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'src'))
import stride
DEST=HERE.parents[2]/'outputs'/'Train5080'/'Phase4C'
def collect():
    rows=[]
    for phase,study in [('p4','p4walk01'),('p4b','p4b01')]:
        src=HERE.parent/phase/'archive/results'/study
        for i,(stage,c,seed) in enumerate(json.loads((src/'locked.json').read_text())['plan'],1):
            if phase=='p4b' and stage!='pilot':
                continue
            for arm in ('0','1'):
                f,=(src/'diagnostics').glob(f's{seed}-{c}{arm}-*.npz')
                meta=json.loads(f.with_suffix('.json').read_text())
                assert meta['sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
                scored=json.loads(f.with_suffix('.scores.json').read_text())['episodes']
                assert len(scored)==20
                with np.load(f,allow_pickle=False) as z:
                    for r in scored:
                        row=dict(study=study,pair=i,stage=stage,case=c,seed=seed,arm='R'+arm,start=r['start'],full=r['full'],eligible=r['eligible'],original_gait=r['gait'])
                        if r['full']:
                            q=z['p'+str(r['start'])]
                            force=z['f'+str(r['start'])]
                            s=stride.measure(q,force)
                            row.update(**s,asym_over_limit=None if s['step_asym'] is None else s['step_asym']>.25,
                                       original_switch_hz=r['switch_hz'],original_slip_fraction=r['slip_fraction'])
                        rows.append(row)
    return rows

def summarize(rows):
    res=[]
    for study,pair,arm in dict.fromkeys((r['study'],r['pair'],r['arm']) for r in rows):
        records=[r for r in rows if (r['study'],r['pair'],r['arm'])==(study,pair,arm)]
        a=[r for r in records if r['full']]
        n=len(a)
        asym=[r for r in a if r['step_asym'] is not None]
        keys=['lead_ok','symmetry_ok','clearance_ok','stride_ok']
        first=a[0]
        summary={k:first[k] for k in ('study','pair','stage','case','seed','arm')}
        overlaps = collections.Counter(''.join(x for k,x in zip(keys,'LSC') if not r[k]) or 'pass' for r in a)
        summary.update(total=len(records),full=n,eligible=sum(r['eligible'] for r in records),original_gait_pass=sum(r['original_gait'] for r in records),
                       right_ahead_pct=round(statistics.mean(r['right_ahead'] for r in a)*100,3),
                       right_always=sum(r['right_ahead']==1 for r in a),left_always=sum(r['left_ahead']==1 for r in a),
                       no_sustained_swap=sum(r['lead_changes']==0 for r in a),
                       asym_measurable=len(asym),asym_over_25pct=sum(r['asym_over_limit'] for r in asym),
                       zero_or_negative_placement=sum(r['step_r'] is not None and r['step_l'] is not None and min(r['step_r'],r['step_l'])<=0 for r in a),
                       avg_right_placement_cm=round(statistics.mean(r['step_r'] for r in a if r['step_r'] is not None)*100,2) if any(r['step_r'] is not None for r in a) else None,
                       avg_left_placement_cm=round(statistics.mean(r['step_l'] for r in a if r['step_l'] is not None)*100,2) if any(r['step_l'] is not None for r in a) else None,
                       **{k.replace('_ok','_fail'):sum(not r[k] for r in a) for k in keys},
                       **{'only_'+k:overlaps[k] for k in ('L','S','C','LS','LC','SC','LSC')})
        res.append(summary)
    return res

def csvwrite(dest,rows):
    with dest.open('w',encoding='utf8',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':
    rows=collect()
    stats=summarize(rows)
    DEST.mkdir(exist_ok=True,parents=True)
    csvwrite(DEST/'Historical-Stride-Episodes.csv',rows)
    csvwrite(DEST/'Historical-Stride-Pairs.csv',stats)
    for r in stats:
        print(*[r[k] for k in ('study','pair','arm','full','no_sustained_swap','asym_measurable','asym_over_25pct','zero_or_negative_placement','avg_right_placement_cm','avg_left_placement_cm')])
    for arm in ['R0','R1','all']:
        print(arm, {k:sum(r[k] for r in stats if r['study']=='p4walk01' and arm in (r['arm'],'all')) for k in ('full','no_sustained_swap','asym_measurable','asym_over_25pct','zero_or_negative_placement','original_gait_pass','lead_fail','clearance_fail','stride_fail')})
