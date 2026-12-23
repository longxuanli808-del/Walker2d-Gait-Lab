"""Rebuild Phase 4E.7 English reports from a partial or complete local collection."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
from statistics import mean, median

FROZEN = Path(__file__).resolve().parent.parent / 'p4e6/archive/results/p4e06'
M = 1_000_000
TARGETS = tuple(i * M for i in (2, 4, 6, 8, 10))
STARTS = list(range(460000, 460020))
CHECKS = ('pace', 'upright', 'ground', 'balanced', 'alternating', 'low_slip',
          'drag_ok', 'period_ok', 'lead_ok', 'symmetry_ok', 'clearance_ok')
MEASURES = ('post_speed', 'step_hz', 'placement_m', 'landing_bw', 'unloaded')
GATES = {'R0_walk': 'baseline walking', 'R1_walk': 'walking', 'strict_repair': 'strict walking',
         'matched': 'match count', 'observed': 'baseline event rate',
         'resolved': 'residual event rate', 'lower_rate': 'cadence reduction',
         'longer_placement': 'lead increase', 'no_new_impacts': 'new hard landing'}


def read(path, default=None):
    return json.loads(path.read_bytes()) if path.is_file() else default


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def write(path, data):
    tmp = path.with_suffix(path.suffix + '.part')
    tmp.write_bytes(data.encode('utf-8'))
    tmp.replace(path)


def table(dest, name, rows, empty_fields=None):
    buf = io.StringIO(newline='')
    fields = list(dict.fromkeys(key for row in rows for key in row)) or empty_fields
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    write(dest / f'Phase4E7-{name}.csv', buf.getvalue())


def trials(path, slot, steps):
    tag = f's47401-cadence{slot}-{steps//M}M'
    data = read(path / 'diagnostics' / (tag + '.scores.json'))
    if data is None:
        return None
    require(data.get('label', tag) == tag, f'Wrong evaluation label for {tag}')
    rows = sorted(data['episodes'], key=lambda r: r['start'])
    require([r['start'] for r in rows] == STARTS, f'Unexpected starts for {tag}')
    require(len({r['initial_hash'] for r in rows}) == len(STARTS), 'Duplicate initial states')
    for r in rows:
        good = r['gait']
        require(good == (r['symptom'] is not None), f'Invalid symptom denominator for {tag}')
        if good:
            require(r['full'] and all(r[k] for k in CHECKS), f'Invalid walking label for {tag}')
            require(r['symptom'] == (r['step_hz'] > 5 and r['placement_m'] < .30),
                    f'Invalid symptom label for {tag}')
    return rows


def describe(arm, steps, rows):
    good = [r for r in rows if r['gait']]
    hits = sum(r['symptom'] for r in good)
    return dict(arm=arm, training_steps=steps, total=len(rows), full=sum(r['full'] for r in rows),
                walking=len(good), strict_walks=sum(r['unloaded'] <= .10 for r in good),
                unscored=len(rows)-len(good), symptom_n=hits, rate=hits/len(good) if good else None,
                median_duration_s=median(r['seconds'] for r in rows),
                **{k: mean(r[k] for r in good) if good else None for k in MEASURES})


def contrast(left, right, x, y, screen=False):
    require([r['initial_hash'] for r in x] == [r['initial_hash'] for r in y],
            f'Initial states disagree for {left} to {right}')
    rows = [(a,b) for a,b in zip(x,y) if a['gait'] and b['gait']
            and abs(a['post_speed'] - b['post_speed']) <= .20]
    n = len(rows)
    hit = [sum(pair[i]['symptom'] for pair in rows) if n else None for i in (0, 1)]
    changes = {k: mean(b[k]-a[k] for a,b in rows) if n else None for k in MEASURES}
    new = sum(b['hard_landing'] and not a['hard_landing'] for a,b in rows) if n else None
    gates = {}
    if screen:
        gates = dict(R0_walk=sum(r['gait'] for r in x) >= 16,
                     R1_walk=sum(r['gait'] for r in y) >= 16,
                     strict_repair=sum(r['gait'] and r['unloaded'] <= .1 for r in y) >= 16,
                     matched=n >= 10, observed=n > 0 and hit[0]*10 >= n*3,
                     resolved=n > 0 and hit[1]*10 <= n,
                     lower_rate=n > 0 and changes['step_hz'] <= -.5,
                     longer_placement=n > 0 and changes['placement_m'] >= .05,
                     no_new_impacts=n > 0 and new == 0)
    return dict(left=left, right=right, matched=n, starts=[a['start'] for a,b in rows],
                R0_hits=hit[0], R1_hits=hit[1], changes=changes, new_impacts=new,
                gates=gates, passed=all(gates.values()) if gates else None)


def verify(ref, result):
    if not ref:
        return
    for key in ('matched', 'R0_hits', 'R1_hits', 'passed', 'gates', 'starts'):
        if key in ref:
            require(ref[key] == result[key], f'Pair mismatch in {key}')
    for key, value in ref.get('changes', {}).items():
        calc = result['changes'][key]
        require(value == calc or (value is not None and calc is not None and
                                  math.isclose(value, calc, rel_tol=1e-6, abs_tol=1e-8)),
                f'Change differs for {key}')


def flat(pair, step):
    return dict(steps=step, left=pair['left'], right=pair['right'], matched=pair['matched'],
                left_hits=pair['R0_hits'], right_hits=pair['R1_hits'], new_impacts=pair['new_impacts'],
                **{'delta_'+k:v for k,v in pair['changes'].items()},
                **{'gate_'+k:v for k,v in pair['gates'].items()},
                screen_pass=pair['passed'], starts=' '.join(map(str,pair['starts'])))


def fmt(v, scale=1, signed=False):
    if v is None:
        return '—'
    return f'{v*scale:+.3f}' if signed else f'{v*scale:.3f}'


def count(v, n):
    return f'{v}/{n}' if n else '—'


def explain(pair):
    if not pair['matched']:
        return 'No matched walks' if pair['gates']['R1_walk'] else 'Walking and match count'
    missed = [GATES[k] for k,v in pair['gates'].items() if not v]
    return ', '.join(missed) if missed else 'Met all checks'


def build(folder, dest):
    doc = read(folder/'results.json', {})
    queue = read(folder/'queue.json', {})
    status = queue.get('status','waiting')
    reproduction = read(folder/'reproduction.json') or {}
    matched = reproduction.get('matched')
    history = {r['steps']:r for r in doc.get('history', [])}
    frozen = folder.parent / 'p4e06'
    if not (frozen / 'diagnostics').is_dir():
        frozen = FROZEN
    ref = {k:trials(frozen, i, 2*M) for i,k in enumerate(('R0','A'))}
    require(all(ref.values()), 'Missing frozen Phase 4E.6 reference scores')
    data = {(2*M,k):v for k,v in ref.items()}
    summaries, pairs, checks, episodes = [], [], [], []
    active, comparisons = {}, {}
    for step in TARGETS:
        row = history.get(step, {})
        for i, arm in enumerate(('B','C')):
            label = row.get('R'+str(i))
            if not label:
                continue
            rows = trials(folder, i, step)
            if not rows:
                continue
            actual = describe(arm, step, rows)
            for k in ('total','full','walking','strict_walks','symptom_n'):
                require(k not in label or label[k] == actual[k], f'Different {k} for {arm} at {step}')
            require(label.get('steps',step) == step, f'Wrong checkpoint for {arm}')
            data[step,arm] = rows
            test = contrast('R0',arm,ref['R0'],rows,True)
            verify((row.get('vs_baseline') or {}).get(arm),test)
            active[step,arm] = test
        for left,right in [('A','B'),('B','C')]:
            x = ref['A'] if left=='A' else data.get((step,left))
            y = data.get((step,right))
            if x and y:
                comparisons[step,left,right] = contrast(left,right,x,y)
    for (step,arm), rows in data.items():
        stats = describe(arm, step, rows)
        summaries.append(stats)
        checks.append(dict(arm=arm, training_steps=step, full=stats['full'],
                           **{k:sum(r[k] for r in rows) for k in CHECKS}, walking=stats['walking']))
        for r in rows:
            episodes.append(dict(arm=arm, training_steps=step, **r))
    for (step,arm), pair in active.items():
        pairs.append(flat(pair,step))
    for (step,left,right), pair in comparisons.items():
        pairs.append(flat(pair,step))
    output = ['# Walker2d | Rapid short steps', '',
              f'Phase 4E.7 · {status} · {len(active)}/10 checkpoint evaluations collected · training seed 47401', '',
              '## Primary result at 10 million steps', '']
    for arm in ('B','C'):
        pair = active.get((10*M,arm))
        if pair is None:
            note = 'No evaluation available.' if status in ('done','failed') else 'Awaiting evaluation.'
        elif pair['passed']:
            note = 'Met the numerical screen. Independent motion review remains open.'
        elif pair['matched'] == 0:
            note = 'The effect on rapid short steps cannot be estimated.'
        else:
            note = 'Unmet criteria include ' + explain(pair) + '.'
        if pair is not None:
            walks = sum(r['gait'] for r in data[10*M,arm])
            note = f'{walks}/20 walks, {pair["matched"]} matches to R0. ' + note
        output.append(f'- **{arm}** · {note}')
    for left,right in [('A','B'), ('B','C')]:
        pair = comparisons.get((10*M,left,right))
        if not pair:
            continue
        n = pair['matched']
        if not n:
            note = 'No eligible matches.'
        else:
            x, y, d = pair['R0_hits'], pair['R1_hits'], pair['changes']
            note = (f'Affected walks changed from {x}/{n} to {y}/{n}. '
                    f'Cadence changed by {d["step_hz"]:+.2f} steps/s and lead by {d["placement_m"]*100:+.2f} cm.')
        output.append(f'- **{left} → {right}** · {note}')
    rep = {True:'At 2M, B matched A on policy parameters, Adam state, normalization statistics and all 20 recorded trajectories.',
           False:'B differed from A at 2M. Differences at later checkpoints can reflect a different training path.',
           None:'The 2M reproduction check for B is pending.'}[matched]
    if matched is False:
        missed = [k for k,v in reproduction.get('checks',{}).items() if not v]
        if missed:
            rep += ' The mismatched fields were ' + ', '.join(missed) + '.'
    output += ['', rep, '',
               'R0 is the frozen fault baseline. A is the previous 2M repair attempt. B retains the reward used for A. C adjusts the reward for alternating foot contacts according to spacing and time between steps. Both new fits begin from scratch. Each comparison uses the same 20 initial states (460000–460019). Only 10M is the primary endpoint. Earlier rows describe training progress.', '',
               '## Walking and rapid short steps', '',
               '| Fit | Steps | Full 8 s | Walks | Affected / walks | Speed (m/s) | Steps/s | Lead (cm) |',
               '|---|---:|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        n = s['walking']
        output.append(f"| {s['arm']} | {s['training_steps']//M}M | {s['full']}/20 | {n}/20 | "
                      f"{count(s['symptom_n'], n)} | {fmt(s['post_speed'])} | {fmt(s['step_hz'])} | "
                      f"{fmt(s['placement_m'],100)} |")
    output += ['', 'A valid walk must finish eight seconds and satisfy all eleven walking checks. The last seven seconds determine the gait measures. The target requires more than 5 steps/s and median forward foot separation under 30 cm at touchdown. Only passing walks enter the means and event counts. A dash means the measure is unavailable.', '',
               '## Repair screen against the frozen 2M baseline', '',
               'Both fits need at least 16/20 walking passes. At least 10 same-start pairs must walk at speeds within 0.20 m/s. The event must occur in at least 30% of matched R0 walks and at most 10% after the edit. Cadence must decrease by at least 0.50 steps/s and foot separation must increase by at least 5 cm, with no new hard landings.', '',
               '| Fit | Steps | Matched | R0 affected | Fit affected | Δ steps/s | Δ lead (cm) | Unmet checks |',
               '|---|---:|---:|---:|---:|---:|---:|---|']
    def entry(label, step, p, extra):
        n, delta = p['matched'], p['changes']
        return (f"| {label} | {step//M}M | {n} | {count(p['R0_hits'],n)} | {count(p['R1_hits'],n)} | "
                f"{fmt(delta['step_hz'],1,True)} | {fmt(delta['placement_m'],100,True)} | {extra} |")
    for (step, arm), p in active.items():
        output.append(entry(arm, step, p, explain(p)))
    if not active:
        output.append('| Pending | — | — | — | — | — | — | — |')
    output += ['', '## Matched comparisons', '',
               'A → B compares the fixed 2M reference with each B checkpoint under the same reward. B → C compares rewards at equal training budgets. Each row uses its own matching starts. Changes are right minus left. Small matched sets can be unrepresentative.', '',
               '| Contrast | Steps | Matched | Left affected | Right affected | Δ steps/s | Δ lead (cm) | Δ speed (m/s) |',
               '|---|---:|---:|---:|---:|---:|---:|---:|']
    for (step, left, right), p in comparisons.items():
        output.append(entry(left+' → '+right,step,p,fmt(p['changes']['post_speed'],1,True)))
    if not comparisons:
        output.append('| Pending | — | — | — | — | — | — | — |')
    output += ['', 'The 20 evaluation starts probe a single training seed. Reusing these starts across checkpoints does not establish cross-seed reliability. The frozen fault baseline remains at 2M, so the B → C comparison is the direct equal-budget contrast. Recurrence has not been tested.', '',
               '[Summary](Phase4E7-Summary.csv) · [Walking checks](Phase4E7-Checks.csv) · [Pairs](Phase4E7-Pairs.csv) · [Episodes](Phase4E7-Episodes.csv)', '']
    dest.mkdir(parents=True, exist_ok=True)
    for name, rows in [('Summary',summaries), ('Checks',checks), ('Pairs',pairs), ('Episodes',episodes)]:
        fields = flat(contrast('R0','A',ref['R0'],ref['A'],True),2*M).keys() if not rows else None
        table(dest,name,rows,fields)
    write(dest/'Phase4E7-Report.md','\n'.join(output))
    print(f'{len(active)}/10 new evaluations · {len(episodes)} trials including frozen references · {status}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('results',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    build(args.results,args.output)
