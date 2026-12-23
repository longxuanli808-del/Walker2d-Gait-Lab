"""Phase 4C offline stride screen for stock Walker2d-v5. No policy or reward inputs.

These are exploratory engineering limits for this task, not human norms.
q contains positions at 125 Hz including the endpoint. z contains individual
foot loads in body weights and slip speeds at 500 Hz before each physics step.
"""
import numpy as np


def _runs(mask):
    delta = np.diff(np.r_[0, np.asarray(mask, dtype=np.int8), 0])
    return [(int(i), int(j)) for i, j in zip(np.flatnonzero(delta == 1), np.flatnonzero(delta == -1))]


def _kinematics(pos):
    """Horizontal foot centers relative to hip and lower capsule edge above ground."""
    hip_z = pos[:, 1] - .2 * np.cos(pos[:, 2])
    xs, zs = [], []
    for i in (3, 6):  # right, left
        a = pos[:, 2] - pos[:, i]
        b = a - pos[:, i + 1]
        c = b - pos[:, i + 2]
        xs.append(-.45*np.sin(a) - .50*np.sin(b) + .10*np.cos(c))
        heel = hip_z - .45*np.cos(a) - .50*np.cos(b)
        zs.append(heel - np.maximum(.20*np.sin(c), 0.) - .06)
    return np.stack(xs, axis=1), np.stack(zs, axis=1)


def _stances(force):
    # Remove <8 ms bursts and bridge <40 ms interruptions before requiring 20 ms support.
    merged = []
    for start, end in _runs(force >= .05):
        if end - start < 4:
            continue
        if merged and start - merged[-1][1] < 20:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return [(a,b) for a,b in merged if b-a >= 10]


def _med(sequence):
    return float(np.median(sequence)) if sequence else None


def _score(x, height, load):
    separation = x[:,0] - x[:,1]
    right = float(np.mean(separation > 0))
    left = float(np.mean(separation < 0))
    leads = sorted((a, sign) for sign in (1,-1)
                   for a,b in _runs(sign*separation >= .10) if b-a >= 5)
    changes = sum(a[1] != b[1] for a,b in zip(leads, leads[1:]))
    lead_ok = min(right,left) >= .25 and changes >= 7
    # One complete swing from toe-off to the next substantial strike of that foot.
    placements, clearances = [[],[]], [[],[]]
    for k in range(2):
        supports = _stances(load[:,k])
        for (_,end),(start,_) in zip(supports,supports[1:]):
            # First 125 Hz pose on or after toe-off. Stop strictly before contact.
            swing = height[(end+3)//4:(start+3)//4,k]
            clearances[k].append(float(np.max(swing)))
            # Interpolate between bracketing control frames at 500 Hz strike time.
            j,r = divmod(start,4)
            diff = separation[j] + .25*r*(separation[j+1]-separation[j])
            placements[k].append(float(diff if k==0 else -diff))
    sr,sl = map(_med,placements)
    cr,cl = map(_med,clearances)
    asym = None
    if sr is not None and sl is not None and min(sr,sl) > 0:
        asym = 2*abs(sr-sl)/(sr+sl)
    enough = min(map(len,placements)) >= 3
    forward = all(4*sum(d >= .10 for d in leg) >= 3*len(leg) for leg in placements)
    symmetry = enough and forward and asym is not None and min(sr,sl) >= .15 and asym <= .25
    clear = enough and min(cr,cl) >= .02 and all(
        4*sum(h >= .01 for h in leg) >= 3*len(leg) for leg in clearances)
    return dict(right_ahead=right, left_ahead=left, lead_changes=changes,
                strikes_r=len(placements[0]), strikes_l=len(placements[1]),
                step_r=sr, step_l=sl, step_asym=asym, clear_r=cr, clear_l=cl,
                lead_ok=lead_ok, symmetry_ok=symmetry, clearance_ok=clear,
                stride_ok=lead_ok and symmetry and clear)


def measure(q,z):
    """Score the 7 s post-warmup segment of a full 8 s trial. Null = unmeasurable."""
    q = np.asarray(q,dtype=np.float64)
    z = np.asarray(z,dtype=np.float64)
    if q.shape != (1001,9) or z.ndim != 2 or z.shape[0] != 4000 or z.shape[1] < 2:
        raise ValueError("Expected a full 8-second Walker2d trace")
    if not np.isfinite(q).all() or not np.isfinite(z[:,:2]).all() or np.any(z[:,:2]<0):
        raise ValueError("Invalid pose or load")
    x,h = _kinematics(q[125:1000])
    return _score(x,h,z[500:,:2])


def selftest():
    """Alternating placement, permanent lead, asymmetric steps, and low clearance."""
    i = np.arange(875)
    phase = (i % 100) / 100
    x = .2*np.cos(2*np.pi*phase[:,None])*np.array([1.,-1.])
    load = np.column_stack((phase < .5, phase >= .5))
    h = (~load)*.04
    force = load.repeat(4,axis=0).astype(float)
    good = _score(x,h,force)
    assert good['stride_ok'] and good['lead_changes']==17 and good['step_asym'] < 1e-8
    assert not _score(x+np.array([.5,0]),h,force)['lead_ok']
    assert not _score(x+np.array([.1,0]),h,force)['symmetry_ok']
    assert not _score(x,h*.1,force)['clearance_ok']
    assert not _score(x,h,force*0)['stride_ok']
