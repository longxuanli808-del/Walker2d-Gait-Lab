"""Phase 4E.10. Fixed-budget comparison. Evaluate walking before scoring each case."""
from statistics import mean
from measures import CHECKS, inspect_walk as check, selftest as measure_tests
plan=[('repair','heel',47401)]
cases=tuple(r[1] for r in plan)
def setting(key):
    assert key[:-1] in cases and key[-1] in '01'
    return key,None
def budget(stage):
    assert stage=='repair'
    return 10000000
def jobkey(group,seed):return f'{group}-{seed}'
def starts(stage,c,seed):
    x=481000+1000*plan.index((stage,c,seed))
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
        slip=avg('slip_fraction'),step_hz=avg('step_hz'),placement_m=avg('placement_m'),landing_bw=avg('landing_bw'),heel_cm=avg('heel_cm'),pitch_deg=avg('pitch_deg'),no_lower=avg('no_lower'))
def label(rows,steps=0):
    assert len(rows)==20
    r=summarize(rows)
    assert all((x['symptom'] is not None)==x['gait'] for x in rows)
    n=r['walking']
    r.update(steps=steps,fast_n=sum(int(x['fast_short']) for x in rows if x['gait']),strict_walks=sum(x['gait'] and x['unloaded']<=.10 for x in rows),
        eligible_baseline=n>=16 and 10*r['symptom_n']>=3*n,
        rate=r['symptom_n']/n if n else None)
    return r


import heel
def inspect_walk(row,q,z,case='heel'):
    assert case=='heel'
    check(row,q,z,'cadence')
    return heel.inspect(row,q,z)
def selftest():
    measure_tests()
    heel.selftest()
    assert list(starts(*plan[0]))==list(range(481000,481020))
