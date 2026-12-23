"""Reconstruct alternating contacts and explain rejected candidate steps."""
import sys
from pathlib import Path
import numpy as np

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME / 'src'))
from stride import _kinematics, _stances


def contacts(x, h, z):
    events, kept = [], []
    for side in range(2):
        stances = _stances(z[:, side])
        for (_, off), (start, end) in zip(stances, stances[1:]):
            j, b = divmod(start, 4)
            dx = x[:, side] - x[:, 1-side]
            lead = (dx[j]*(4-b) + dx[j+1]*b) / 4
            swing = h[(off+3)//4:(start+3)//4, side]
            lift = float(swing.max()) if len(swing) else -1.
            events.append((start, side, end, lead, lift))
    events.sort()
    for event in events:
        t, side, end, lead, lift = event
        if lead < .10 or lift < .01 or end-t < 10:
            continue
        if not kept or side != kept[-1][1]:
            kept.append(event)
    return events, kept


def intervals(events):
    dt = np.diff([e[0] for e in events])
    if len(dt) < 2 or dt.mean() == 0:
        return None, None
    return np.std(dt)/dt.mean(), 500/dt.mean()


def counts(q, z, ep):
    x, h = _kinematics(q[125:].astype('f8'))
    events, kept = contacts(x, h, z[500:])
    enough = all(sum(e[1] == side for e in kept) >= 3 for side in (0, 1))
    post, rate = intervals(kept) if enough else (None, None)
    early, raw = intervals(events)
    if post is None:
        assert ep['period_cv'] is None and ep['step_hz'] is None
    else:
        assert np.isclose(ep['period_cv'], post) and np.isclose(ep['step_hz'], rate)
    return dict(contacts=len(events), same_side=sum(a[1]==b[1] for a,b in zip(events, events[1:])),
                below_10_cm=sum(e[3]<.10 for e in events), below_1_cm_lift=sum(e[4]<.01 for e in events),
                retained=len(kept), support_CV=early, retained_CV=post, support_rate_Hz=raw,
                step_rate_Hz=rate, median_right_cm=None if ep.get('step_r') is None else 100*ep['step_r'],
                median_left_cm=None if ep.get('step_l') is None else 100*ep['step_l'])


def main(folder=None, dest=None):
    from audit_motion import datasets, write_table, SOURCE, DEST
    out = (dest or DEST) / 'MotionAudit'
    lines = ['# Phase 4E.6 | Contact timing', '',
        'Each row summarizes the median over complete trials, including walking failures. The last seven seconds use 500 Hz force readings. A contact is a sustained stance after a swing. A verified step requires 10 cm of lead, 1 cm of clearance, sufficient contact duration and alternating sides. Exclusion counts may overlap. CV is the standard deviation of intervals divided by their mean. A dash indicates that no interval series could be scored.', '',
        '| Fit | Complete | Contacts | Same side | Below lead | Below lift | Retained | Contact CV | Step CV |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    rows = []
    for case, arm, path, _, episodes in datasets(folder or SOURCE):
        full = []
        with np.load(path, allow_pickle=False) as tr:
            for ep in episodes:
                key = str(ep['start'])
                row = dict(checkpoint=path.stem, case=case, arm=arm, start=key,
                           full=ep['full'], walk=ep['gait'], target=ep['symptom'])
                assert (row['target'] is not None) == row['walk']
                if ep['full']:
                    row.update(counts(tr['p'+key], tr['f'+key], ep))
                    full.append(row)
                rows.append(row)
        stats = []
        for k in ('contacts','same_side','below_10_cm','below_1_cm_lift','retained','support_CV','retained_CV'):
            values = [r[k] for r in full if r[k] is not None]
            stats.append(f'{np.median(values):.3f}' if values else '—')
        lines.append('| ' + ' | '.join([path.stem, str(len(full)), *stats]) + ' |')
    if rows:
        out.mkdir(parents=True, exist_ok=True)
        write_table(out / 'Intervals.csv', rows)
        lines += ['', '[Per-trial intervals](Intervals.csv) · [Contact audit](Audit.md)', '']
        (out / 'Intervals.md').write_text('\n'.join(lines), encoding='utf8')


if __name__ == '__main__':
    main()
