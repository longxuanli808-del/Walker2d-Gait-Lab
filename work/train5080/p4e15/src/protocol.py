"""Phase 4E.6. Three pilots. Evaluate walking before scoring each case."""
from statistics import mean
from measures import CHECKS, inspect_walk, selftest as measure_tests
plan=[('pilot','cadence',47401),('pilot','impact',27401),('pilot','flight',37401)]
cases=tuple(r[1] for r in plan)
def setting(key):
    assert key[:-1] in cases and key[-1] in '01'
    return key,None
def budget(stage):
    assert stage=='pilot'
    return 2000000
def jobkey(group,seed):return f'{group}-{seed}'
def starts(stage,c,seed):
    x=460000+1000*plan.index((stage,c,seed))
    return range(x,x+20)
def summarize(rows):
    good=[r for r in rows if r['gait']]
    def avg(k):
        vals=[r[k] for r in good if r.get(k) is not None]
        return mean(vals) if vals else None
    return dict(checks={k:sum(bool(x[k]) for x in rows) for k in CHECKS},
        total=len(rows),full=sum(x['full'] for x in rows),walking=len(good),
        pace_n=sum(x['pace'] for x in rows),symptom_n=sum(int(x['symptom']) for x in good),
        speed=avg('post_speed'),signed_mean_deg=avg('signed_mean_deg'),abs_tilt_deg=avg('tilt_deg'),
        unloaded=avg('unloaded'),minor=avg('minor'),peak20_bw=avg('peak20_bw'),switch_hz=avg('switch_hz'),
        slip=avg('slip_fraction'),step_hz=avg('step_hz'),placement_m=avg('placement_m'),landing_bw=avg('landing_bw'))
def label(rows):
    assert len(rows)==20
    r=summarize(rows)
    assert all((x['symptom'] is not None)==x['gait'] for x in rows)
    n=r['walking']
    r.update(strict_walks=sum(x['gait'] and x['unloaded']<=.10 for x in rows),
        eligible_baseline=n>=16 and 10*r['symptom_n']>=3*n,
        rate=r['symptom_n']/n if n else None)
    return r

def assess(stage,c,seed,a,b=None):
    assert [x['start'] for x in a]==list(starts(stage,c,seed))
    assert len({x['initial_hash'] for x in a})==20
    r0=label(a)
    res=dict(stage=stage,case=c,seed=seed,steps=budget(stage),R0=r0,R1=None,
       matched=None,starts=[],R0_hits=None,R1_hits=None,gates={},passed=None,changes={})
    if b is None:return res
    assert r0['eligible_baseline']
    assert [(x['start'],x['initial_hash']) for x in a]==[(y['start'],y['initial_hash']) for y in b]
    r1=label(b)
    pairs=[(x,y) for x,y in zip(a,b) if x['gait'] and y['gait'] and abs(x['post_speed']-y['post_speed'])<=.20]
    n=len(pairs)
    hits=[sum(int(i[j]['symptom']) for i in pairs) if n else None for j in (0,1)]
    def delta(k):
        return mean(y[k]-x[k] for x,y in pairs) if n else None
    gates=dict(R0_walk=r0['walking']>=16,R1_walk=r1['walking']>=16,strict_repair=r1['strict_walks']>=16,
        matched=n>=10,observed=n>0 and hits[0]*10>=3*n,resolved=n>0 and hits[1]*10<=n)
    changes={k:delta(k) for k in ('post_speed','step_hz','placement_m','landing_bw','unloaded')}
    if c=='cadence':
        gates.update(lower_rate=n>0 and changes['step_hz']<=-.5,
            longer_placement=n>0 and changes['placement_m']>=.05,
            no_new_impacts=n>0 and all(not y['hard_landing'] or x['hard_landing'] for x,y in pairs))
    res.update(R1=r1,matched=n,starts=[x['start'] for x,y in pairs],R0_hits=hits[0],R1_hits=hits[1],
        gates=gates,passed=all(gates.values()),changes=changes)
    return res
def verdict(results):
    out={c:'pending' for c in cases}
    for r in results:
        out[r['case']]=('R0 missed' if not r['R0']['eligible_baseline'] else
                       'R1 pending' if not r['R1'] else 'pilot passed, review pending' if r['passed'] else 'repair missed')
    return out
def selftest():
    measure_tests()
    assert len(set(x for t in plan for x in starts(*t)))==60
    def fixture(t,valid,hits,fixed=False):
        return [dict({k:i<valid for k in CHECKS},start=s,initial_hash=str(s),full=True,post_speed=1.3,
            step_hz=3.5 if fixed else 5.4,placement_m=.34 if fixed else .18,landing_bw=2.,hard_landing=False,
            unloaded=.13 if i<hits and t[1]=='flight' else .01,symptom=i<hits if i<valid else None)
            for i,s in enumerate(starts(*t))]
    for trial in plan:
        a=fixture(trial,20,6)
        b=fixture(trial,20,2,True)
        assert assess(*trial,a,b)['passed']
        assert not assess(*trial,a,fixture(trial,20,3,True))['passed']
        assert not assess(*trial,fixture(trial,15,15))['R0']['eligible_baseline']
        assert not assess(*trial,fixture(trial,20,5))['R0']['eligible_baseline']
        failed=assess(*trial,a,fixture(trial,0,0,True))
        assert not failed['passed'] and failed['matched']==0 and failed['R1_hits'] is None
        assert assess(*trial,fixture(trial,0,0))['R0']['rate'] is None
    a=fixture(plan[2],20,20)
    assert label(a)['strict_walks']==0 and label(a)['eligible_baseline']
    assert not assess(*plan[2],a,fixture(plan[2],16,1,True))['passed']
