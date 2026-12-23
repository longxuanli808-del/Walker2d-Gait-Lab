"""Offline stance and matched-gait supplement for a verified Phase 4E.12 archive."""
from pathlib import Path
from statistics import mean, median
import hashlib
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
LOCAL = HERE / 'src'
ARCHIVE = HERE / 'archive'
sys.path.insert(0, str(LOCAL if LOCAL.is_dir() else ARCHIVE / 'training' / 'p4e12'))
import heel
import report12 as report

# Within each row the three columns describe the same set of paired starts.
MEASURES = (
    ('heel_cm', 'Loaded heel clearance (cm)', 1, 2),
    ('sustained_cm', 'Sustained heel level (cm)', 1, 2),
    ('pitch_deg', 'Foot pitch (degrees)', 1, 2),
    ('knee_abs_deg', 'Knee angle magnitude (degrees)', 1, 2),
    ('ankle_abs_deg', 'Ankle angle magnitude (degrees)', 1, 2),
    ('shin_abs_deg', 'Shin deviation from vertical (degrees)', 1, 2),
    ('post_speed', 'Speed (m/s)', 1, 3),
    ('step_hz', 'Alternating steps per second', 1, 3),
    ('placement_m', 'Foot separation at landing (cm)', 100, 2),
    ('landing_bw', 'Landing load (body weights)', 1, 3),
    ('unloaded', 'Time without effective support (%)', 100, 2),
    ('tilt_deg', 'Mean absolute torso tilt (degrees)', 1, 2),
    ('left_load', 'Left foot impulse share (%)', 100, 2),
    ('step_asym', 'Step asymmetry (%)', 100, 2),
    ('clear_l', 'Left swing clearance (cm)', 100, 2),
    ('clear_r', 'Right swing clearance (cm)', 100, 2),
    ('drag_l_s', 'Longest left drag (ms)', 1000, 2),
    ('drag_r_s', 'Longest right drag (ms)', 1000, 2),
    ('slip_fraction', 'Sustained loaded slip (%)', 100, 2),
)


def stances(data, row):
    """Match heel.inspect exactly, including its time alignment and float64 conversion."""
    key = str(row['start'])
    q = np.asarray(data['p' + key], dtype='f8')
    force = np.asarray(data['f' + key], dtype='f8')
    report.require(q.shape == (1001, 9) and force.shape == (4000, 5), 'Bad trace shape ' + key)
    scored = q[125:1000]
    heights, pitch = heel._geometry(scored)
    mask = force[500::4, :2] >= .05
    report.require(mask.any() and abs(np.median(pitch[mask])-row['pitch_deg'])<1e-6,
                   'Mismatched posture samples at start '+key)
    knee = scored[:, [4, 7]]
    ankle = scored[:, [5, 8]]
    shin = scored[:, 2, None] - scored[:, [3, 6]] - knee
    def angle_magnitude(radians):
        return float(np.median(np.abs(np.degrees(np.arctan2(np.sin(radians[mask]),np.cos(radians[mask]))))))
    row.update(knee_abs_deg=angle_magnitude(knee),ankle_abs_deg=angle_magnitude(ankle),
               shin_abs_deg=angle_magnitude(shin))
    levels = {}
    for j, side in enumerate(('r', 'l')):
        values = heel._stance_levels(force[500:, j], heights[:, j])
        report.require(len(values) == row['stances_' + side] >= 3 and
                       np.isfinite(values).all() and
                       np.count_nonzero(values > .02) == row['missed_lower_' + side],
                       'Stance counts disagree with walk score ' + key + ' ' + side)
        levels[side] = values.tolist()
    return levels


def describe(values):
    if not values:
        return '—'
    hit = sum(x <= .02 for x in values)
    return f'{hit}/{len(values)} · {100 * min(values):.2f} / {100 * median(values):.2f}'


def load_fit(folder, split, arm, step):
    rows = report.trials(folder, split, arm, step)
    report.require(rows is not None, f'Missing scores for {split} {arm} {step}')
    tag = f's47401-heel{int(arm == "V4")}-{step}S' + ('-hold' if split == 'held' else '')
    trace = folder / 'diagnostics' / (tag + '.npz')
    rec = json.loads(trace.with_suffix('.json').read_bytes())
    report.require(rec['label'] == tag and rec['sha256'] == hashlib.sha256(trace.read_bytes()).hexdigest()
                   and rec['starts'] == [r['start'] for r in rows], 'Trace mismatch ' + tag)
    pooled = {'r': [], 'l': []}
    walks = [r for r in rows if r['gait']]
    with np.load(trace, allow_pickle=False) as data:
        for row in walks:
            levels = stances(data, row)
            for side in pooled:
                pooled[side].extend(levels[side])
            row['sustained_cm'] = 100 * median(levels['l'] + levels['r'])
    name = arm + (f' +{step // 1_000_000}M' if step else ' +0')
    early = sum(not r['full'] for r in rows)
    other = len(rows) - early - len(walks)
    line = (f'| {name} | {len(walks)}/20 | {early} | {other} | {describe(pooled["l"])} | '
            f'{describe(pooled["r"])} | {describe(pooled["l"] + pooled["r"])} |')
    return name, rows, line


def table(lines, folder, split):
    first, steps = report.SPLITS[split]
    label = 'Held-out' if split == 'held' else 'Development'
    lines.extend([f'## {label} starts {first}–{first + 19}', '',
                  '| Model | Walks | Early | Other | Left | Right | Both feet |',
                  '|---|---:|---:|---:|---:|---:|---:|'])
    fits = {}
    hashes = None
    for step in steps:
        for arm in report.variants(step):
            name, rows, line = load_fit(folder, split, arm, step)
            sample = [(r['start'], r['initial_hash']) for r in rows]
            if hashes is None:
                hashes = sample
            report.require(hashes == sample, 'Different initial states for ' + name)
            fits[name] = rows
            lines.append(line)
    lines.append('')
    return fits


def comparison(lines, fits):
    names = ('Source +18M', 'H +26M', 'V4 +26M')
    all_rows = list(zip(*(fits[k] for k in names)))
    common = [r for r in all_rows if report.matched(*r)]
    lines.extend(['## Change on the same held-out starts', '',
                  f'All three policies passed at comparable speeds on **{len(common)}/20** starts. '
                  'A match requires the same initial state and a speed range no greater than 0.20 m/s. '
                  'Each walk contributes equally to these averages. Changes use unrounded measurements. '
                  'For percentages, changes are in percentage points.', ''])
    if common:
        lines.extend(['| Measure | Source +18M | H +26M | V4 +26M | H change | V4 change | V4 minus H at +26M |',
                      '|---|---:|---:|---:|---:|---:|---:|'])
        for key, title, scale, digits in MEASURES:
            vals = [mean(row[key] * scale for row in col) for col in zip(*common)]
            source, control, staged = vals
            fields = [f'{x:.{digits}f}' for x in vals]
            fields.extend(f'{x:+.{digits}f}' for x in (control - source, staged - source, staged - control))
            lines.append('| ' + title + ' | ' + ' | '.join(fields) + ' |')
        lines.extend(['', 'Common starts are ' + ', '.join(str(r[0]['start']) for r in common) + '.', ''])
    else:
        lines.extend(['No three-way change estimate is available.', ''])
    # Preserve interpretable within-arm changes even when the three-way intersection is empty.
    lines.extend(['Each comparison below uses a separate set of paired walks at similar speeds. '
                  'The subsets may differ. Small subsets may exclude the hardest starts.', '',
                  '| Branch | Matches | Sustained heel level (cm) | Knee magnitude (°) | Ankle magnitude (°) | Speed (m/s) | Steps/s | Landing load (body weights) |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for name, i, j in [('Source to H', 0, 1), ('Source to V4', 0, 2), ('H to V4', 1, 2)]:
        pairs = [(x[i], x[j]) for x in all_rows if report.matched(x[i], x[j])]
        changes = [f'{mean(b[k] - a[k] for a,b in pairs):+.3f}' if pairs else '—'
                   for k in ('sustained_cm', 'knee_abs_deg','ankle_abs_deg','post_speed', 'step_hz', 'landing_bw')]
        lines.append(f'| {name} | {len(pairs)}/20 | ' + ' | '.join(changes) + ' |')
    lines.extend(['', 'These changes subtract the first policy from the second. For H to V4, both policies were evaluated at +26M.', ''])


def build(folder, dest):
    folder, dest = Path(folder), Path(dest)
    report.require(json.loads((folder / 'queue.json').read_bytes())['status'] == 'done',
                   'This supplement needs a completed archive')
    lines = ['# Walker2d · Heel lowering and gait changes', '',
             'Phase 4E.12 · Training seed 47401 · Supplementary analysis', '',
             'The source is the V3 policy at +18M from Phase 4E.11. H returned to the original H reward. V4 adjusted the rewards for starting to walk and for knee and ankle posture. '
             '+26M includes the additional 8M steps. The held-out starts are new for all three policies. '
             'Development results describe intermediate checkpoints.', '',
             'Each foot cell shows **lowered stances / usable stances · lowest / median sustained height in cm**. '
             'The last column pools stances across both feet. A dash means no qualifying walks. Early trials ended before eight seconds. '
             'Other trials completed eight seconds but missed at least one walking check. Both counts remain in the 20 starts.', '',
             'For each complete stance in the last seven seconds, consider consecutive samples at 125 Hz with at least 5% body weight '
             'on the foot at both samples. Take the larger height in each pair and then the smallest of those values. '
             'A stance counts as lowered at **2 cm or less**. Stances without such a loaded pair are excluded. '
             'Only passing walks contribute stances. Each stance counts once, so longer sequences can contribute more observations.', '']
    held = table(lines, folder, 'held')
    comparison(lines, held)
    table(lines, folder, 'development')
    lines.extend(['## Interpretation', '',
                  'Heel height uses the bottom of the rear endpoint of the simulated foot capsule. '
                  'The load signal covers the entire foot and cannot establish heel pressure. '
                  'Evaluation traces cannot determine how often training awarded a bonus. '
                  'Persistent toe support is assessed per walk when either foot misses lowering on at least 80% of usable stances. '
                  'Pooled counts alone cannot decide whether the repair passed.', '',
                  'Knee and ankle magnitudes use the absolute angles of the simulated hinges relative to their neutral positions. '
                  'The shin measure gives absolute deviation from vertical. Foot pitch retains its sign. '
                  'Each angle uses the median across loaded samples of both legs in one walk. '
                  'Smaller joint angles alone do not establish a healthier gait.', '',
                  'In the change tables, sustained heel level is the within-walk median of stance levels across both feet. '
                  'Loaded heel clearance instead takes the median across all loaded foot samples. '
                  'Landing load uses the lower empirical 90th percentile of peak 20 ms averages during the first 80 ms after alternating touchdowns. '
                  'These are descriptive results for one training seed. Repeated stances are not independent runs.', ''])
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / 'Secondary-Gait-Measures.md'
    report.write(out, '\n'.join(lines))
    return out


if __name__ == '__main__':
    default = HERE.parents[2] / 'outputs' / 'Train5080' / 'Phase4E12' if LOCAL.is_dir() else HERE / 'rebuilt'
    print(build(ARCHIVE / 'results' / 'p4e12', default))
