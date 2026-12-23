"""Explain event omissions without changing any frozen outcomes."""
from pathlib import Path
import csv, io, numpy as np
from audit_motion import datasets, base, _kinematics, _stances
from statistics import median
def cv(events):
    dt=np.diff([v[0] for v in events])
    if len(dt)<2:return None,None
    return np.std(dt)/np.mean(dt),500/np.mean(dt)
def counts(q,z,ep):
    x,h=_kinematics(q[125:].astype('f8'))
    events=[]
    for side in range(2):
        st=_stances(z[500:,side])
        for (_,e),(t,d) in zip(st,st[1:]):
            j,b=divmod(t,4)
            dx=x[:,side]-x[:,1-side]
            lead=(dx[j]*(4-b)+dx[j+1]*b)/4
            lift=max(h[(e+3)//4:(t+3)//4,side])
            events.append((t,side,lead,lift))
    events.sort()
    kept=[]
    for event in events:
        if event[2]<.10 or event[3]<.01:continue
        if not kept or event[1]!=kept[-1][1]:kept.append(event)
    enough=all(sum(e[1]==side for e in kept)>=3 for side in (0,1))
    post,rate=cv(kept) if enough else (None,None)
    early,raw_hz=cv(events)
    if post is not None:
        assert np.isclose(ep['period_cv'],post) and np.isclose(ep['step_hz'],rate)
    else:assert ep['period_cv'] is None
    return dict(contacts=len(events),same_side=sum(a[1]==b[1] for a,b in zip(events,events[1:])),
       below_10_cm=sum(e[2]<.10 for e in events),below_1_cm_lift=sum(e[3]<.01 for e in events),
       retained=len(kept),support_CV=early,retained_CV=post,support_rate_Hz=raw_hz,step_rate_Hz=rate,
       median_right_cm=(100*ep['step_r'] if ep.get('step_r')!=None else None),
       median_left_cm=(100*ep['step_l'] if ep.get('step_l')!=None else None))
def main():
    out=base/'Phase4E'/'MotionAudit'
    content=['# When a step is excluded','',
    'Exploratory diagnostic only. Counts and walking decisions in the locked studies are unchanged. The table shows within-fit medians over complete trials. The last seven seconds of each trial are used. All times come from the 500 Hz force records.','',
    'Support events are the starts of sustained contacts after a swing, following the registered merging of very brief interruptions and removal of short bursts. The official check then requires at least 10 cm forward placement, 1 cm clearance and opposite feet in succession. CV is the standard deviation of the intervals divided by their mean. A regular sequence of contacts can yield irregular intervals among retained events. A dash means there is no measurable interval series.','',
    '| Checkpoint | Complete | Contacts | Consecutive same side | Below 10 cm | Below lift | Retained | Support CV | Retained CV |',
    '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    rows=[]
    for label,data,episodes in datasets():
        r=[]
        with np.load(io.BytesIO(data),allow_pickle=False) as z:
            for ep in episodes:
                key=str(ep['start'])
                row=dict(checkpoint=label,start=key,full=ep['full'],walk=ep['gait'])
                if ep['full']:
                    row.update(counts(z['p'+key],z['f'+key],ep))
                    r.append(row)
                rows.append(row)
        def typical(k):
            seq=[x[k] for x in r if x[k]!=None]
            return f'{median(seq):.3f}' if seq else '—'
        fields=['contacts','same_side','below_10_cm','below_1_cm_lift','retained','support_CV','retained_CV']
        content.append('| '+' | '.join([label,str(len(r)), *map(typical,fields)])+' |')
        print(content[-1])
        if label=='s27401-cadence0-2M':
            assert len(r)==14 and all(x['same_side']==x['below_1_cm_lift']==0 and x['below_10_cm']>0 and x['support_CV']<.04 and x['retained_CV']>.30 and max(x['median_right_cm'],x['median_left_cm'])<15 for x in r)
    content+=['','At seed 27401, all 14 complete R0 trials alternated sides in the support sequence. Rejected short placements interrupted the retained sequence. The interval check alone cannot establish irregular physical contact timing. Independently, both foot-specific median placements fell below 15 cm in all 14 trials. Six more trials ended early. These observations do not rescue the baseline. [Per-trial data](Intervals.csv).','']
    (out/'Intervals.md').write_text('\n'.join(content),encoding='utf8')
    with (out/'Intervals.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for a in rows for k in a)))
        w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
