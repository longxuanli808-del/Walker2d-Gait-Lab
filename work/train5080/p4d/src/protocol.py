"""Phase 4D prospective, paired screen. Gate both policies before comparing target events."""
from statistics import mean
from measures import CHECKS, inspect_walk, selftest as measure_tests
cases=('cadence','impact','flight')
plan=[(stage,c,base+1+i) for stage,base in [('pilot',7300),('validation',8300),('validation',9300)]
      for i,c in enumerate(cases)]
def jobkey(group,seed):
    return f'{group}-{seed}'
def starts(stage,c,seed):
    assert (stage,c,seed) in plan
    x=310000+10000*((seed-7301)//1000)+100*cases.index(c)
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
    return dict(case=c,stage=stage,seed=seed,matched=n,starts=[t[0]['start'] for t in paired],
                R0_hits=hits[0],R1_hits=hits[1],R0=m0,R1=m1,gates=gates,passed=all(gates.values()))
def verdict(results):
    out={}
    for c in cases:
        done={t['seed']:t for t in results if t['case']==c}
        expected={seed for _,case,seed in plan if case==c}
        assert set(done)<=expected
        out[c]=('NOT QUALIFIED' if any(not t['passed'] for t in done.values()) else
                'QUALIFIED' if set(done)==expected else 'PENDING')
    return out
def skips(results):
    rejected={r['case']:r for r in results if r['stage']=='pilot' and not r['passed']}
    return {str(i):'Pilot missed '+', '.join(k for k,v in rejected[c]['gates'].items() if not v)
            for i,(stage,c,_) in enumerate(plan,1) if stage=='validation' and c in rejected}
def selftest():
    measure_tests()
    assert len(set(s for phase,c,t in plan for s in starts(phase,c,t)))==9*20
    def fixture(arm,valid,hits):
        return [dict({k:i<valid for k in CHECKS},start=s,initial_hash=str(s),full=True,
                    post_speed=1.3, symptom=i<hits if i<valid else None)
                for i,s in enumerate(starts('pilot','cadence',7301))]
    def check(a,b):return assess('pilot','cadence',7301,a,b)
    a,b=fixture(0,20,6),fixture(1,20,2)
    assert check(a,b)['passed'] and not skips([check(a,b)])
    assert not check(a,fixture(1,20,3))['passed']
    assert not check(fixture(0,20,5),b)['passed']
    assert not check(fixture(0,15,10),fixture(1,20,0))['passed']
    failure=check(a,fixture(1,0,0))
    assert not failure['passed'] and failure['matched']==0
    assert set(skips([failure]))=={'4','7'} and verdict([failure])['cadence']=='NOT QUALIFIED'
    for r in a:r['post_speed']=1.52
    assert not check(a,b)['passed']
