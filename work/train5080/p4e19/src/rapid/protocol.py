"""Fixed 4M continuation endpoint from a shared 8M model. Twenty shared development starts."""
from statistics import mean
from measures import CHECKS, inspect_walk, selftest as measure_tests

STAGES = {'R3': 'cadence3'}
STARTS = range(1710000,1710020)
STEPS = 4_000_000

def setting(key):
    assert key in STAGES.values()
    return key,None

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
    r.update(strict_walks=n,  # In 4E.19 Rapid, unloaded time is diagnostic only.
        eligible_baseline=n>=16 and 10*r['symptom_n']>=3*n,
        rate=r['symptom_n']/n if n else None)
    return r

def score_trace(rec,trace_file):
    import numpy as np
    import detector
    from secondary import toe_label
    rows=detector.score(rec,trace_file)
    assert len({r["initial_hash"] for r in rows})==20
    with np.load(trace_file,allow_pickle=False) as data:
        for r in rows:
            tag=str(r["start"])
            q,z=data["p"+tag],data["f"+tag]
            inspect_walk(r,q,z,"cadence")
            r["persistent_toe"]=toe_label(r,q,z)
    return dict(label(rows),rows=rows)

def selftest():
    from detector import selftest as test_detector
    from secondary import selftest as test_toe
    test_detector()
    test_toe()
    measure_tests()
    assert len(STARTS)==20
    rows=[dict({k:i<16 for k in CHECKS},start=s,full=True,unloaded=.02,
               symptom=i<5 if i<16 else None) for i,s in enumerate(STARTS)]
    rows[0].update(ground=False, unloaded=.15)
    x=label(rows)
    assert x["checks"]["ground"] == 15
    assert x["strict_walks"]==x["walking"]==16 and x["eligible_baseline"] and x["symptom_n"]==5
    rows[0]['symptom']=False
    assert not label(rows)['eligible_baseline']
