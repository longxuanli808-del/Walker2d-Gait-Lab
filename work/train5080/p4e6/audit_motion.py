"""Independent checks on committed Phase 4E.6 poses and forces. No training."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME / 'src'))
import detector
from measures import CHECKS, LIMITS, inspect_walk, _motion
from stride import _kinematics

SOURCE = HOME / 'archive/results/p4e06'
DEST = HOME.parents[2] / 'outputs/Train5080/Phase4E6'


def committed(folder):
    """Only paired cases with a published second result may include R1 files."""
    seen = set()
    for score in json.loads((folder / 'results.json').read_bytes())['results']:
        case, seed = score['case'], int(score['seed'])
        assert case in ('cadence', 'impact', 'flight') and seed not in seen
        seen.add(seed)
        if score.get('R0') is None:
            assert score.get('R1') is None
            continue
        count = 1 if score.get('R1') is None else 2
        files = [folder / 'diagnostics' / f's{seed}-{case}{arm}-2M.npz' for arm in range(count)]
        yield case, seed, files


def source_meta(path):
    meta = json.loads(path.with_suffix('.json').read_bytes())
    assert meta['label'] == path.stem
    assert path.stem == f"s{meta['train_seed']}-{meta['group']}-2M"
    assert meta['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert meta['steps'] == 2_000_000
    assert len(meta['episodes']) == len(set(meta['starts'])) == 20
    assert [r['start'] for r in meta['episodes']] == meta['starts']
    assert len({r['initial_hash'] for r in meta['episodes']}) == 20
    return meta


def datasets(folder):
    for case, seed, files in committed(folder):
        first = None
        for i, path in enumerate(files):
            meta = source_meta(path)
            assert meta['train_seed'] == seed
            reset = [(r['start'], r['initial_hash']) for r in meta['episodes']]
            if i:
                assert first == reset
            else:
                first = reset
            scores = json.loads(path.with_suffix('.scores.json').read_bytes())['episodes']
            assert [r['start'] for r in scores] == meta['starts']
            yield case, f'R{i}', path, meta, scores


def check_trial(r, reference, q, force, case):
    """Unscored trials must retain a missing event across both walking screens."""
    actual = inspect_walk(dict(r), q, force, case)
    for k in ('start', 'initial_hash', 'full', *CHECKS, 'symptom'):
        assert actual[k] == reference[k], (case, actual['start'], k)
    for k in ('step_hz', 'placement_m', 'landing_bw', 'unloaded', 'period_cv', 'post_speed'):
        a, b = actual.get(k), reference.get(k)
        assert (a is None and b is None) or (
            a is not None and b is not None and np.isclose(a, b, rtol=1e-8, atol=1e-10)
        ), (case, actual['start'], k)
    assert (actual['symptom'] is not None) == actual['gait']
    strict = bool(actual['gait'] and actual['unloaded'] <= LIMITS['flight'])
    if case != 'flight':
        assert strict == actual['gait']
    elif actual['gait']:
        assert actual['unloaded'] <= LIMITS['flight_ceiling']
        assert actual['symptom'] == (not strict)
    row = dict(start=r['start'], full=r['full'], walk=actual['gait'],
               target=actual['symptom'], strict_walk=strict,
               strict_target=actual['symptom'] if strict else None)
    if not r['full']:
        return row
    q = q[125:].astype('f8')
    z = force[500:].astype('f8')
    x, h = _kinematics(q)
    hip = q[:, 0] - .2 * np.sin(q[:, 2])
    adjusted = _motion(x, h, hip, z)
    assert adjusted['step_hz'] == actual['step_hz']
    hypothetical = bool(actual['eligible'] and adjusted['drag_ok'] and
                        all(actual[k] for k in CHECKS[:-1] if k != 'drag_ok'))
    row.update(drag_ok=actual['drag_ok'], hip_drag_ok=adjusted['drag_ok'],
               drag_label_changed=actual['drag_ok'] != adjusted['drag_ok'],
               hip_walk_changed=hypothetical != actual['gait'],
               hip_drag_max_ms=round(1000 * max(adjusted['drag_r_s'], adjusted['drag_l_s'])),
               unsupported_fraction=actual['unloaded'], landing_bw=actual['landing_bw'],
               cadence_hz=actual['step_hz'], placement_cm=None if actual['placement_m'] is None
               else 100 * actual['placement_m'])
    if actual['step_hz'] is None:
        return row
    from audit_intervals import contacts
    _, kept = contacts(x, h, z)
    assert len(kept) == adjusted['landings_l'] + adjusted['landings_r']
    positions, slip20, slip = [], [], []
    for start, side, end, _, _ in kept:
        pos = x[:, side] + hip
        positions.append(np.interp(start / 4, np.arange(len(pos)), pos))
        motion = z[start:end, side+2] * (z[start:end, side] >= .05) / 500
        slip20.append(sum(motion[:10]))
        slip.append(sum(motion))
    row.update(successive_distance_cm=100*np.median(np.diff(positions)),
               initial_loaded_motion_cm=100*np.median(slip20), loaded_motion_cm=100*np.median(slip))
    return row


def write_table(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main(folder=SOURCE, dest=DEST):
    rows = []
    lines = ['# Phase 4E.6 | Walking and contact audit', '',
        'These secondary checks leave recorded labels unchanged. Counts use 20 evaluation starts per policy. Only a walking pass can receive an event label. An empty event field or a dash indicates that the behavior was unassessable.', '',
        'The flight screen allows up to 20% unsupported time to test for an event above 10%. The strict companion uses a 10% ceiling for every case. Both share all other walking criteria. A flight event and a strict walking pass are mutually exclusive by construction. Unsupported time measures foot load and does not directly measure foot height.', '',
        '| Fit | Role | Complete | Walks | Target / walks | Unscored | Strict walks | Drag changes | Walk changes |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    descriptive = []
    for case, arm, path, meta, scores in datasets(folder):
        subset = []
        trials = detector.score(meta, path)
        with np.load(path, allow_pickle=False) as tr:
            for r, saved in zip(trials, scores, strict=True):
                key = str(r['start'])
                row = dict(label=path.stem, case=case, arm=arm, sha256=meta['sha256'])
                row.update(check_trial(r, saved, tr['p'+key], tr['f'+key], case))
                rows.append(row)
                subset.append(row)
        good = [r for r in subset if r['walk']]
        assert len(good) == sum(r['target'] is not None for r in subset)
        event = f"{sum(r['target'] for r in good)}/{len(good)}" if good else '—'
        counts = [sum(r.get(k, False) for r in subset)
                  for k in ('strict_walk', 'drag_label_changed', 'hip_walk_changed')]
        fmt = [path.stem, arm, sum(r['full'] for r in subset), len(good), event, 20-len(good), *counts]
        lines.append('| ' + ' | '.join(map(str, fmt)) + ' |')
        print(lines[-1])
        medians = []
        for k in ('cadence_hz', 'placement_cm', 'successive_distance_cm',
                  'initial_loaded_motion_cm', 'loaded_motion_cm', 'landing_bw', 'unsupported_fraction'):
            values = [r[k] for r in good if r.get(k) is not None]
            factor = 100 if k == 'unsupported_fraction' else 1
            medians.append(f'{factor*np.median(values):.2f}' if values else '—')
        descriptive.append('| ' + ' | '.join([path.stem, *medians]) + ' |')
    if not rows:
        return
    lines += ['', 'The drag calculation was repeated with the actual hip location, torso x minus 0.20 m times the sine of torso pitch. The final columns count changes in drag and overall walking labels across complete trials. Any discrepancy requires review. A disagreement cannot upgrade a failed trial.', '',
        '## Median measures among walking passes', '',
        'The last seven seconds of complete trials are scored. Lead measures the forward distance between foot centers at verified touchdown. Successive distance measures movement between alternating landing centers in world coordinates. Motion integrates absolute tangential contact speed while foot load is at least 5% of body weight, over the first 20 ms or the full stance. Landing load uses the registered within-trial 90th percentile in body weights.', '',
        '| Fit | Steps/s | Lead (cm) | Successive (cm) | Motion 20 ms (cm) | Motion stance (cm) | Landing (BW) | Unsupported (%) |',
        '|---|---:|---:|---:|---:|---:|---:|---:|', *descriptive, '',
        '[Per-trial data](Audit.csv) · [Contact timing](Intervals.md)', '']
    out = dest / 'MotionAudit'
    out.mkdir(parents=True, exist_ok=True)
    write_table(out / 'Audit.csv', rows)
    (out / 'Audit.md').write_text('\n'.join(lines), encoding='utf8')
    from audit_intervals import main as intervals
    intervals(folder, dest)


if __name__ == '__main__':
    main()
