"""Secondary gait outcomes on the original flight trials. No reclassification."""
import csv
import sys
from statistics import mean
import numpy as np
from report13 import HERE, DEST, FOLDER, SPLITS, trials, match
sys.path[:0]=[str(HERE/'src'),str(HERE.parent/'p4e12/src')]
import heel

def annotate(folder,split,arm,m):
    rows=trials(folder,split,arm,m)
    path=folder/'diagnostics'/('s37401-flight%d-%dM%s.npz'%(int(arm[1]),m,'-hold' if split=='Held-out' else ''))
    result=[]
    with np.load(path,allow_pickle=False) as z:
        for x in rows:
            d={k:None for k in heel.FIELDS if k!='symptom'}
            if x['gait']:
                start=str(x['start'])
                measured=heel.inspect(dict(x),z['p'+start],z['f'+start])
                d.update({k:measured[k] for k in d})
                assert d['persistent_toe'] is not None
                assert all(x[k] is not None for k in ('fast_short','hard_landing','symptom'))
            result.append(dict(x,**d))
    return result

def rate(g,key):
    return f'{sum(r[key] for r in g)}/{len(g)}' if g else '—'

def render(split,arm,m,rows):
    g=[r for r in rows if r['gait']]
    levels=[]
    for cutoff in (1,2,3):
        key='no_lower' if cutoff==2 else f'no_lower_{cutoff}cm'
        levels.append(f"{sum(r[key]>=.8 for r in g)}/{len(g)}" if g else '—')
    assert levels[1]==rate(g,'persistent_toe')
    val=f"{mean(r['heel_cm'] for r in g):.2f}" if g else '—'
    return (f"| {split} | {arm} {m}M | {len(g)}/20 | {rate(g,'symptom')} "
            f"| {levels[1]} | {levels[0]} | {levels[2]} | {rate(g,'fast_short')} | {rate(g,'hard_landing')} | {val} |")

def build():
    heel.selftest()
    lines=['# Secondary gait measures for the flight experiment','',
           'These observations do not change the walking or flight decision. The denominator for every event is the number of walks passing the flight-specific screen. A dash means the event could not be assessed.','',
           '| Starts | Policy | Walks | Excess flight | Toe (2 cm) | Toe (1 cm) | Toe (3 cm) | Rapid steps | Hard landing | Median heel height, mean (cm) |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    details=[]
    for split,(_,levels) in SPLITS.items():
        ref=annotate(FOLDER,split,'R0',2)
        for a,m in [('R0',2)]+[('R1',i) for i in levels]:
            t=ref if a=='R0' else annotate(FOLDER,split,a,m)
            if split=='Held-out' and a=='R1' and m==10:
                pairs=match(ref,t)
            lines.append(render(split,a,m,t))
            for x in t:
                row=dict(split=split,policy=a,steps=m*10**6,start=x['start'],finished=x['full'],walk=x['gait'])
                row.update({k:x[k] if x['gait'] else None for k in ('unloaded','excess_flight','persistent_toe','heel_cm','pitch_deg','no_lower_r','no_lower_l','stances_r','stances_l','fast_short','step_hz','placement_m','hard_landing','landing_bw')})
                details.append(row)
    assert len(details)==180
    lines+=['','## Held-out comparison at comparable speed','']
    if pairs:
        lines+=['Both policies completed a qualifying walk from the same start and differed by at most 0.20 m/s.','',
                '| Event | R0 at 2M | R1 at 10M | Present in both | Newly present | No longer present |',
                '|---|---:|---:|---:|---:|---:|']
        for k,title in [('symptom','Excess flight'),('persistent_toe','Persistent toe posture'),('fast_short','Rapid short steps'),('hard_landing','Hard landing')]:
            a,b=zip(*pairs)
            counts=[sum(x[k]==l and y[k]==r for x,y in pairs) for l,r in [(True,True),(False,True),(True,False)]]
            lines.append(f'| {title} | {rate(a,k)} | {rate(b,k)} | {counts[0]} | {counts[1]} | {counts[2]} |')
    else:
        lines+=['No speed-matched pair of qualifying walks was available. The change in secondary gait events is unassessable.']
    lines+=['','## Measurement notes','',
            'The heel measurement uses the rear endpoint of the simulated foot during load. For each foot, a stance counts as lowered when its heel stays within 2 cm of the floor for two consecutive loaded samples. A trial meets the persistent toe criterion if either foot misses that condition in at least 80% of its observed complete stances. The 1 cm and 3 cm columns show sensitivity to the height cutoff. Foot loads do not resolve contact pressure between the forefoot and heel.','',
            'Rapid short steps require more than five steps per second and median placement under 30 cm. A hard landing requires the prespecified touchdown load statistic to exceed four times body weight. The R1 reward does not target heel lowering. This comparison uses the flight baseline and tests no prior toe repair.','',
            '[Trial data](Secondary-Gait-Measures.csv) · [Flight report](Phase4E13-Report.md) · [Replay](Replay.html)','']
    with (DEST/'Secondary-Gait-Measures.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=details[0])
        w.writeheader()
        w.writerows(details)
    (DEST/'Secondary-Gait-Measures.md').write_text('\n'.join(lines),encoding='utf8')
    print('\n'.join(lines[:16]))

if __name__=='__main__':build()
