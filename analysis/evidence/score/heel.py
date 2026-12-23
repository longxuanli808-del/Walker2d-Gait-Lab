"""Exploratory Walker2d heel-lowering diagnostic after the unchanged walking screen.

The heel is the bottom of the foot capsule at its rear endpoint. A loaded
foot has a normal force of at least 0.05 BW. The data do not separate force
at the rear and front of a foot. These thresholds define simulation events.
"""
import numpy as np
import stride

FIELDS = ('heel_cm', 'pitch_deg', 'heel_high_fraction', 'no_lower',
          'no_lower_r', 'no_lower_l', 'stances_r', 'stances_l',
          'missed_lower_r', 'missed_lower_l', 'no_lower_1cm',
          'no_lower_3cm', 'persistent_toe', 'symptom')


def _geometry(pos):
    hip = pos[:, 1] - .20*np.cos(pos[:, 2])
    a = pos[:, 2, None] - pos[:, [3, 6]]
    b = a - pos[:, [4, 7]]
    c = b - pos[:, [5, 8]]
    h = hip[:, None] - .45*np.cos(a) - .50*np.cos(b) - .06
    return h, np.degrees(np.arctan2(np.sin(c), np.cos(c)))


def _stance_levels(force, height):
    # Position sample i coincides with the force at physics substep 4*i.
    # The lowest two-sample maximum is the lowest height maintained over
    # two consecutive loaded 125 Hz sample bins. Ignore unobservable stances.
    levels = []
    for start, end in stride._stances(force):
        if start == 0 or end == len(force):
            continue
        lo, hi = (start+3)//4, (end+3)//4
        loaded = force[4*lo:4*hi:4] >= .05
        ok = loaded[1:] & loaded[:-1]
        if np.any(ok):
            h = height[lo:hi]
            levels.append(float(np.min(np.maximum(h[1:], h[:-1])[ok])))
    return np.asarray(levels)


def inspect(row, q, z):
    """Preserve fast_short and gait. Only a passing walk receives a toe label."""
    row.update(dict.fromkeys(FIELDS))
    if not row['full']:
        return row
    q, z = np.asarray(q, dtype='f8'), np.asarray(z, dtype='f8')
    if (q.shape != (1001, 9) or z.shape != (4000, 5)
            or not np.isfinite(q).all() or not np.isfinite(z).all()
            or np.any(z[:, :2] < 0)):
        raise ValueError('Invalid Walker2d position or foot load trace')
    height, pitch = _geometry(q[125:1000])
    load = z[500:, :2]
    mask = load[::4] >= .05
    if np.any(mask):
        row.update(heel_cm=float(np.median(height[mask])*100),
                   pitch_deg=float(np.median(pitch[mask])),
                   heel_high_fraction=float(np.mean(height[mask] > .05)))
    sides = []
    for j, side in enumerate(('r','l')):
        levels = _stance_levels(load[:, j], height[:, j])
        sides.append(levels)
        row['stances_'+side] = len(levels)
        row['missed_lower_'+side] = int(np.sum(levels > .02))
        if len(levels) >= 3:
            row['no_lower_'+side] = float(np.mean(levels > .02))
    if min(map(len, sides)) < 3:
        if row['gait']:
            raise ValueError('Passing walk lacks three complete usable stances per foot')
        return row
    for key, ceiling in [('no_lower', .02), ('no_lower_1cm', .01), ('no_lower_3cm', .03)]:
        row[key] = max(float(np.mean(levels > ceiling)) for levels in sides)
    if row['gait']:
        row['persistent_toe'] = row['symptom'] = (row['no_lower'] >= .80)
    return row


def selftest():
    # Five complete alternating stances per foot. The first and last partial
    # stances on the right must not contribute.
    q = np.zeros((1001, 9))
    q[:, 1] = 1.21
    z = np.zeros((4000, 5))
    z[500:520, 0] = z[-20:, 0] = 1.
    for i in range(5):
        z[600+i*620:700+i*620, 0] = 1.
        z[900+i*620:1000+i*620, 1] = 1.
    def run(gait=True):
        return inspect(dict(full=True, gait=gait, fast_short=True), q, z)
    flat = run()
    assert flat['stances_r'] == flat['stances_l'] == 5
    assert flat['symptom'] is False and flat['fast_short'] is True
    assert flat['no_lower'] == 0 and abs(flat['heel_cm']) < 1e-6
    # Put four right stances on the toes with one low sample each.
    for i in range(4):
        s = 150+i*155
        q[s:s+25, 1] += .10
        q[s:s+25, 5] = -np.pi/6
        q[s+7, 1] = 1.21
    toe = run()
    assert toe['no_lower_r'] == .8 and toe['no_lower_l'] == 0
    assert toe['symptom'] is True and toe['missed_lower_r'] == 4
    assert run(False)['symptom'] is None
    q[158, 1] = 1.21
    assert run()['no_lower'] == .6 and run()['symptom'] is False
    z.fill(0)
    assert run(False)['no_lower'] is None
    short = inspect(dict(full=False, gait=False), None, None)
    assert all(short[k] is None for k in FIELDS)
