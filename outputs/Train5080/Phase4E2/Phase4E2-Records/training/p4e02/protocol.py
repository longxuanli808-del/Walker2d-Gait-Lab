"""Phase 4E.2 prospective, paired screen. Gate both policies before comparing target events."""
from statistics import mean
from measures import CHECKS, inspect_walk, selftest as measure_tests
cases=('cadence',)
plan=[('pilot','cadence',27401),('extension','cadence',28401),
      ('validation','cadence',29401),('validation','cadence',30401)]
def budget(stage):
    return {'pilot':2000000,'extension':4000000,'validation':10000000}[stage]
def jobkey(group,seed):
    return f'{group}-{seed}'
def starts(stage,c,seed):
    assert (stage,c,seed) in plan
    x=420000+1000*plan.index((stage,c,seed))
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
def assess(stage,c,seed,a,b):
    assert [x['start'] for x in a]==[x['start'] for x in b]==list(starts(stage,c,seed))
    assert [x['initial_hash'] for x in a]==[x['initial_hash'] for x in b]
    assert all((r['symptom'] is not None)==r['gait'] for r in a+b)
    paired=[(x,y) for x,y in zip(a,b) if x['gait'] and y['gait'] and abs(x['post_speed']-y['post_speed'])<=.20]
    n=len(paired)
    hits=[sum(int(t[i]['symptom']) for t in paired) for i in (0,1)]
    m0,m1=summarize(a),summarize(b)
    gates=dict(R0_walk=m0['walking']>=16,R1_walk=m1['walking']>=16,matched=n>=10,
               observed=n>0 and 10*hits[0]>=3*n,resolved=n>0 and 10*hits[1]<=n)
    # A numerical pass must also improve cadence and placement. Do not
    # exchange rapid stepping for a new large impact on the matched starts.
    def delta(field):
        return mean(y[field]-x[field] for x,y in paired) if n else None
    gates.update(lower_rate=n>0 and delta('step_hz')<=-.5,
                 longer_placement=n>0 and delta('placement_m')>=.05,
                 no_new_impacts=n>0 and all(not y['hard_landing'] or x['hard_landing'] for x,y in paired))
    return dict(case=c,stage=stage,seed=seed,matched=n,starts=[t[0]['start'] for t in paired],
                R0_hits=hits[0],R1_hits=hits[1],R0=m0,R1=m1,gates=gates,passed=all(gates.values()),
                changes=dict(rate=delta('step_hz'),placement=delta('placement_m'),speed=delta('post_speed')))
def promising(r):
    # Diagnostic only. Screen for both fits approaching actual stepping.
    return all(min(r[a]['checks'][k] for k in ('pace','alternating','lead_ok','clearance_ok'))>=12
               for a in ('R0','R1'))
def skips(results):
    skip={}
    if not results:return skip
    p=results[0]
    if p['passed']:
        skip['2']='No diagnostic extension required'
        if len(results)>1 and not results[1]['passed']:
            skip['4']='First validation failed. Cannot qualify.'
    else:
        if not promising(p):skip['2']='No sustained alternating progress in both arms'
        skip['3']=skip['4']='Development pair did not pass. No confirmation.'
    return skip
def verdict(results):
    state='PENDING'
    if any(not a['passed'] for a in results):state='NOT QUALIFIED'
    elif [a['seed'] for a in results]==[27401,29401,30401]:state='MOTION REVIEW REQUIRED'
    return {'cadence':state}
def selftest():
    measure_tests()
    assert len(set(s for phase,c,t in plan for s in starts(phase,c,t)))==4*20
    def fixture(arm,valid,hits):
        return [dict({k:i<valid for k in CHECKS},start=s,initial_hash=str(s),full=True,
                    post_speed=1.3,step_hz=3.5 if arm else 5.5,placement_m=.34 if arm else .19,hard_landing=False, symptom=i<hits if i<valid else None)
                for i,s in enumerate(starts('pilot','cadence',27401))]
    def check(a,b):return assess('pilot','cadence',27401,a,b)
    a,b=fixture(0,20,6),fixture(1,20,2)
    assert check(a,b)['passed'] and set(skips([check(a,b)]))=={'2'}
    assert not check(a,fixture(1,20,3))['passed']
    assert not check(fixture(0,20,5),b)['passed']
    assert not check(fixture(0,15,10),fixture(1,20,0))['passed']
    failure=check(a,fixture(1,0,0))
    assert not failure['passed'] and failure['matched']==0
    assert set(skips([failure]))=={'2','3','4'} and verdict([failure])['cadence']=='NOT QUALIFIED'
    for r in a:r['post_speed']=1.52
    assert not check(a,b)['passed']

    a,b=fixture(0,20,6),fixture(1,20,2)
    b[1]['hard_landing']=True
    assert not check(a,b)['passed']
    assert verdict([])['cadence']=='PENDING'
    assert verdict([dict(seed=x,passed=True) for x in (27401,29401,30401)])['cadence']=='MOTION REVIEW REQUIRED'
