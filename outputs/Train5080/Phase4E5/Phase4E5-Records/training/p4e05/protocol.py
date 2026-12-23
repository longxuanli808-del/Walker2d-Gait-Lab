"""P4E.5 R0-only diagnostic. A and B are file slots for two KL options."""
from statistics import mean
from measures import CHECKS, inspect_walk, selftest as measure_tests
cases=('cadence',)
plan=[('pilot','cadence',47401),('replication','cadence',48401)]
def setting(key):
    assert key in ('cadence0','cadence1')
    return 'cadence0', (None if key=='cadence0' else .015)
def budget(stage):
    assert stage in ('pilot','replication')
    return 2000000
def jobkey(group,seed):
    return f'{group}-{seed}'
def starts(stage,c,seed):
    assert (stage,c,seed) in plan
    x=440000+1000*plan.index((stage,c,seed))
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
    result=summarize(rows)
    n=result['walking']
    assert all((r['symptom'] is not None)==r['gait'] for r in rows)
    result.update(eligible_baseline=n>=16 and 10*result['symptom_n']>=3*n,
        rate=result['symptom_n']/n if n else None)
    return result

def assess(stage,c,seed,a,b):
    assert [x['start'] for x in a]==[x['start'] for x in b]==list(starts(stage,c,seed))
    hashes=[x['initial_hash'] for x in a]
    assert hashes==[x['initial_hash'] for x in b] and len(set(hashes))==20
    shared=[x['start'] for x,y in zip(a,b) if x['gait'] and y['gait'] and abs(x['post_speed']-y['post_speed'])<=.20]
    return dict(case=c,stage=stage,seed=seed,off=label(a),on=label(b),matched=len(shared),starts=shared)

def skips(results):
    return {}

def verdict(results):
    return {k:('pending' if len(results)<len(plan) else
        ('both seeds met baseline screen' if all(r[k]['eligible_baseline'] for r in results)
         else 'baseline screen missed')) for k in ('off','on')}

def selftest():
    measure_tests()
    assert setting('cadence0')==('cadence0',None) and setting('cadence1')==('cadence0',.015)
    assert len(set(x for trial in plan for x in starts(*trial)))==40
    def case(n,h):
        return [dict({k:i<n for k in CHECKS},start=s,initial_hash=str(s),full=True,
           post_speed=1.2,symptom=i<h if i<n else None) for i,s in enumerate(starts(*plan[0]))]
    assert label(case(16,5))['eligible_baseline']
    assert not label(case(15,15))['eligible_baseline'] and not label(case(16,4))['eligible_baseline']
    assert label(case(0,0))['rate'] is None
    a=assess(*plan[0],case(20,6),case(0,0))
    assert a['matched']==0 and a['off']['eligible_baseline'] and not a['on']['eligible_baseline']
    assert verdict([a])['off']=='pending' and verdict([a,a])['off'].startswith('both')
