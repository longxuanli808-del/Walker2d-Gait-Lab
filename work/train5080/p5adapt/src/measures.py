"""Task-specific Walker2d checks. Pose at 125 Hz, per-foot telemetry at 500 Hz.
All decisions use the last seven seconds of a complete eight-second trial.
The task and thresholds are exploratory. No reward values enter the detector.
"""
import numpy as np
import stride

CHECKS = ('pace','upright','ground','balanced','alternating','low_slip',
          'drag_ok','period_ok','lead_ok','symmetry_ok','clearance_ok','gait')
BASIC_CHECKS = tuple(k for k in CHECKS[:-1] if k != 'ground')
RAPID_CHECKS = BASIC_CHECKS
CASES = ('cadence','impact','flight','reference','toe')
LIMITS = dict(cadence_hz=5., short_m=.30, impact_bw=4., flight=.10,
              flight_ceiling=.20, cv=.30, interval_span_s=5.,
              drag_s=.120, drag_height_m=.01, drag_speed=.20,
              landing_window_s=.08, averaging_s=.02)
_FIELDS = ('landing_bw','landing_max_bw','landing_r_bw','landing_l_bw',
           'landings_r','landings_l','over4','peak20_bw','step_hz','placement_m',
           'period_cv','step_span_s','drag_r_s','drag_l_s','right_ahead',
           'left_ahead','lead_changes','step_r','step_l','step_asym','clear_r',
           'clear_l','strikes_r','strikes_l','fast_short','hard_landing',
           'excess_flight','symptom','signed_mean_deg','forward_share_r',
           'forward_share_l','lead_epsilon_m','transfers_r','transfers_l')


def _upper(values):
    """Lower empirical 90th percentile. A lone high peak cannot exceed the limit."""
    if not values:
        return None
    return float(sorted(values)[9*(len(values)-1)//10])


def peak20(force):
    """Legacy maximum combined load, including late stance. Descriptive only."""
    normal = np.asarray(force, dtype='f8')[:,:2].sum(axis=1)
    return float(np.convolve(normal, np.ones(10), mode='valid').max()/10.)


def _drag_seconds(foot_x, height, trace, leg):
    # Test 8 ms bins. Near the floor, look for unloaded skimming or loaded slip.
    moving = np.abs(np.diff(foot_x))*125 > LIMITS['drag_speed']
    low = np.maximum(height[:-1], height[1:]) < LIMITS['drag_height_m']
    loaded = trace[:,leg].reshape(-1,4) >= .05
    slip = trace[:,leg+2].reshape(-1,4) > LIMITS['drag_speed']
    skimming = moving & ~np.any(loaded,axis=1)
    sliding = (loaded & slip).sum(axis=1) >= 3
    runs = stride._runs(low & (skimming | sliding))
    return max((end-start for start,end in runs), default=0)/125.


def _motion(x, height, hip_x, z, swings=None):
    # x and height include the terminal pose. z columns start with R and L load.
    events = []
    if swings is None:
        swings = stride._swings(x, height, z[:,:2])
    for k,start,end,lead,lift,transferred in swings:
        if not transferred or lift < .01 or lead <= stride.LEAD_EPS_M:
            continue
        # One foot only. No load from before touchdown or from late stance.
        early = z[start:min(end,start+40),k]
        if len(early) < 10:
            continue
        peak = np.convolve(early,np.ones(10),mode='valid').max()/10.
        events.append((start,k,lead,float(peak)))

    alternating = []
    for event in sorted(events):
        if not alternating or event[1] != alternating[-1][1]:
            alternating.append(event)
    loads = [[p for _,foot,_,p in alternating if foot==k] for k in (0,1)]
    enough = min(map(len,loads)) >= 3
    peaks = [p for _,_,_,p in alternating]
    cv = rate = length = span = None
    if enough:
        intervals = np.diff([t for t,_,_,_ in alternating])/500.
        cv = float(np.std(intervals)/np.mean(intervals))
        rate = float(1./np.mean(intervals))
        span = (alternating[-1][0]-alternating[0][0])/500.
        length = float(np.median([d for _,_,d,_ in alternating]))
    drag = [_drag_seconds(x[:,k]+hip_x,height[:,k],z,k) for k in (0,1)]
    return dict(landings_r=len(loads[0]), landings_l=len(loads[1]),
        landing_bw=_upper(peaks) if enough else None,
        landing_max_bw=max(peaks,default=None),
        landing_r_bw=_upper(loads[0]), landing_l_bw=_upper(loads[1]),
        over4=sum(p>LIMITS['impact_bw'] for p in peaks),
        placement_m=length, step_hz=rate, period_cv=cv, step_span_s=span,
        period_ok=bool(enough and cv<=LIMITS['cv'] and span>=LIMITS['interval_span_s']),
        drag_r_s=drag[0], drag_l_s=drag[1], drag_ok=max(drag)<LIMITS['drag_s'])


def _decide(row,case):
    row['excess_flight'] = bool(row['unloaded'] > LIMITS['flight'])
    row['ground'] = bool(row['unloaded'] <= (LIMITS['flight_ceiling'] if case=='flight' else LIMITS['flight']))
    # All tracks use the same walking checks. Only the flight screen applies
    # the existing 20% ceiling. The toe detector runs separately in heel.py.
    row['basic_gait'] = bool(row['full'] and row['eligible'] and
                             all(row[k] for k in BASIC_CHECKS))
    row['gait'] = row['basic_gait'] and (case != 'flight' or row['ground'])
    row['fast_short'] = None if row['step_hz'] is None else bool(
        row['step_hz']>LIMITS['cadence_hz'] and row['placement_m']<LIMITS['short_m'])
    row['hard_landing'] = None if row['landing_bw'] is None else bool(row['landing_bw']>LIMITS['impact_bw'])
    flags = dict(cadence=row['fast_short'], impact=row['hard_landing'],
                 flight=row['excess_flight'], reference=None, toe=None)
    row['symptom'] = flags[case] if row['gait'] else None
    return row


def inspect_walk(row,q,z,case):
    """Mutate one row after detector.evaluate. Failed walking never yields a negative label."""
    if case not in CASES:
        raise ValueError('Unknown case')
    row['legacy_gait'] = bool(row['gait'])
    if not row['full']:
        row.update({k:False for k in CHECKS})
        row.update({k:None for k in _FIELDS})
        row.update(stride_ok=False, placement_count_ok=False, forward_ok=False, basic_gait=False)
        return row
    q,z = np.asarray(q,dtype='f8'),np.asarray(z,dtype='f8')
    if q.shape!=(1001,9) or z.shape!=(4000,5) or not np.isfinite(q).all() or not np.isfinite(z).all() or np.any(z<0):
        raise ValueError('Expected a complete finite Walker2d pose and nonnegative force trace')
    x,h = stride._kinematics(q[125:])
    swings = list(stride._swings(x,h,z[500:,:2]))
    row.update(stride._score(x[:-1],h[:-1],z[500:,:2],swings))
    row.update(_motion(x,h,q[125:,0],z[500:],swings))
    row['peak20_bw'] = peak20(z[500:])
    row['signed_mean_deg'] = float(np.rad2deg(q[126:,2]).mean())
    return _decide(row,case)


def test_rapid_gate():
    fixture = dict.fromkeys(CHECKS,True)
    fixture.update(full=True,eligible=True,unloaded=.35,step_hz=4.,placement_m=.40,landing_bw=2.)
    for case in CASES:
        out = _decide(dict(fixture),case)
        assert out['basic_gait'] and out['excess_flight'] and not out['ground']
        assert out['gait'] == (case!='flight')
        for k in ('full','eligible',*BASIC_CHECKS):
            invalid = _decide(dict(fixture,unloaded=.05,**{k:False}),case)
            assert not invalid['gait'] and invalid['symptom'] is None
    short = dict(fixture, step_hz=6., placement_m=.08, unloaded=.20)
    assert _decide(dict(short),'flight')['symptom']
    assert _decide(dict(short),'cadence')['symptom']
    assert not _decide(dict(short,step_hz=5.),'cadence')['symptom']
    assert not _decide(dict(short,placement_m=.30),'cadence')['symptom']


def selftest():
    stride.selftest()
    test_rapid_gate()
    assert _upper([1.]*9+[8.])==1. and _upper([1.]*8+[8.,8.])==8.
    phase = np.arange(876)%100
    x = .20*np.cos(2*np.pi*phase[:,None]/100)*np.array([1.,-1.])
    loaded = np.column_stack((phase<50,phase>=50))
    h = (~loaded)*.04
    z = np.zeros((3500,5))
    z[:,:2] = loaded[:-1].repeat(4,axis=0)
    hip = np.arange(876)/125.
    m = _motion(x,h,hip,z)
    assert m['period_ok'] and m['drag_ok'] and m['landing_bw']==1.
    assert abs(m['step_hz']-2.5)<1e-9 and abs(m['placement_m']-.4)<1e-9
    z[495:510,0]=10.  # Spike during stance, outside landing windows.
    assert _motion(x,h,hip,z)['landing_bw']==1. and peak20(z)==10.
    assert not _motion(x+np.array([.5,0]),h,hip,z)['period_ok']
    assert not _motion(x,h*.1,hip,z)['drag_ok']
    row = dict(full=False, gait=False)
    assert inspect_walk(row,None,None,'cadence')['symptom'] is None
