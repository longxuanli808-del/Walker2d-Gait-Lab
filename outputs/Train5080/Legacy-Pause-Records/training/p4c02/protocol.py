"""Phase 4C. Locked candidate-specific repair screens, independent of policy reward values."""
from statistics import mean
cases=('cadence','impact')
plan=[(stage,c,seed) for stage,offset in [('pilot',7200),('validation',8200),('validation',9200)]
      for c,seed in zip(cases,(offset+1,offset+2))]
def jobkey(group,seed):return f'{group}-{seed}'
def starts(stage,c):
    x=(210000 if stage=='pilot' else 220000)+100*cases.index(c)
    return range(x,x+20)
def symptom(c,x):
    if not (x['eligible'] and x['pace']):return None
    if c=='cadence':return x['switch_hz']>5.
    if c=='impact':return x['peak20_bw']>4.
    raise ValueError(c)
def assess(stage,c,seed,a,b):
    assert [x['start'] for x in a]==[x['start'] for x in b]==list(starts(stage,c))
    assert [x['initial_hash'] for x in a]==[x['initial_hash'] for x in b]
    paired=[(x,y) for x,y in zip(a,b) if x['symptom'] is not None and y['symptom'] is not None
            and abs(x['post_speed']-y['post_speed'])<=.20]
    n=len(paired)
    hits=[sum(int(t[i]['symptom']) for t in paired) for i in (0,1)]
    def metrics(data):
        val=[x for x in data if x['symptom'] is not None]
        def avg(k):return mean(x[k] for x in val) if val else None
        return dict(checks={k:sum(int(bool(x.get(k))) for x in data) for k in CHECKS},total=len(data),full=sum(x['full'] for x in data),pace_n=len(val),
            symptom_n=sum(x['symptom'] for x in val),walking=sum(x['gait'] for x in data),
            speed=avg('post_speed'),signed_mean_deg=avg('signed_mean_deg'),abs_tilt_deg=avg('tilt_deg'),
            unloaded=avg('unloaded'),minor=avg('minor'),peak20_bw=avg('peak20_bw'),switch_hz=avg('switch_hz'),slip=avg('slip_fraction'))
    m0,m1=metrics(a),metrics(b)
    gates=dict(matched=n>=10,observed=n>0 and 10*hits[0]>=3*n,
               resolved=n>0 and 10*hits[1]<=n,walking=m1['walking']>=16)
    return dict(case=c,stage=stage,seed=seed,matched=n,starts=[t[0]['start'] for t in paired],
                R0_hits=hits[0],R1_hits=hits[1],R0=m0,R1=m1,gates=gates,passed=all(gates.values()))
def verdict(results):
    return {c:('QUALIFIED' if all(t['passed'] for t in ts) else 'NOT QUALIFIED') if len(ts)==2 else 'PENDING'
        for c in cases for ts in [[r for r in results if r['case']==c and r['stage']=='validation']]}


def peak20(force):
    import numpy as np
    normal=force[:,:2].astype('f8').sum(axis=1)
    assert len(normal)>=10
    return float(np.convolve(normal,np.ones(10),mode='valid').max()/10.)

CHECKS=('pace','upright','ground','balanced','alternating','low_slip','rate_ok','load_ok','lead_ok','symmetry_ok','clearance_ok','gait')
def inspect_walk(row,q,z):
    import stride
    row['legacy_gait']=bool(row['gait'])
    if not row['full']:
        row.update({k:False for k in CHECKS})
        row.update(peak20_bw=None,stride_ok=False)
        return row
    row.update(stride.measure(q,z))
    peak=peak20(z[500:])
    row.update(rate_ok=bool(row['switch_hz']<=5.),load_ok=bool(peak<=4.),peak20_bw=peak)
    row['gait']=bool(row['legacy_gait'] and all(row[k] for k in CHECKS[:-1]))
    return row
