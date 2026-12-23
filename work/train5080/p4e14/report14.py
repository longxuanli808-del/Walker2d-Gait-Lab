"""Paired Walker2d flight report from the verified R0 and R1 archives. No training."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from statistics import mean, median

import numpy as np

HERE = Path(__file__).resolve().parent
R0 = HERE / 'archive/results/p4e14'
R1 = HERE.parent / 'p4e13/archive/results/p4e13'
DEST = HERE.parents[2] / 'outputs/Train5080/Phase4E14'
sys.path[:0] = [str(HERE/'src'), str(HERE.parent/'p4e12/src')]
import heel

SEED = 37401
SPLITS = {'Held-out': (550000, (2, 10)), 'Development': (462000, (2, 4, 6, 8, 10))}
CHECKS = dict(pace='speed', upright='torso tilt', ground='unsupported time >20%',
              balanced='load balance', alternating='alternation', low_slip='slip',
              drag_ok='foot drag', period_ok='step timing', lead_ok='alternating lead',
              symmetry_ok='symmetry', clearance_ok='foot clearance')
EVENTS = dict(symptom='excess flight', persistent_toe='persistent toe posture',
              fast_short='rapid short steps', hard_landing='hard landings')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def trials(folder, split, arm, level):
    """Verify the split and flight labels. Use a copy for the separate heel detector."""
    suffix = '-hold' if split == 'Held-out' else ''
    group = f'flight{arm[-1]}'
    tag = f's{SEED}-{group}-{level}M{suffix}'
    base = Path(folder) / 'diagnostics' / tag
    scores = json.loads(base.with_suffix('.scores.json').read_bytes())
    meta = json.loads(base.with_suffix('.json').read_bytes())
    trace = base.with_suffix('.npz')
    first = SPLITS[split][0]
    rows = sorted(scores['episodes'], key=lambda r: r['start'])
    require(scores['label'] == meta['label'] == tag and meta['group'] == group
            and meta['train_seed'] == SEED and meta['steps'] == level*1_000_000
            and [r['start'] for r in rows] == meta['starts'] == list(range(first, first+20))
            and len({r['initial_hash'] for r in rows}) == 20, f'Wrong evaluation set {tag}')
    require(hashlib.sha256(trace.read_bytes()).hexdigest() == meta['sha256'], f'Trace mismatch {tag}')
    with np.load(trace, allow_pickle=False) as z:
        for r in rows:
            key = str(r['start'])
            where = f'{tag} start {key}'
            require(0 < r['steps'] <= 1000 and math.isclose(r['seconds'], r['steps']*.008)
                    and r['full'] == (r['truncated'] and not r['terminated'])
                    and (not r['full'] or r['steps'] == 1000), f'Invalid duration in {where}')
            valid = r['full'] and r['eligible'] and all(r[k] for k in CHECKS)
            require(r['gait'] is valid, f'Invalid walking label in {where}')
            if r['full']:
                require(0 <= r['unloaded'] <= 1 and r['ground'] == (r['unloaded'] <= .20)
                        and math.isfinite(r['post_speed']), f'Invalid measurement in {where}')
            expected = r['unloaded'] > .10 if valid else None
            require(r['symptom'] is expected, f'Invalid flight event in {where}')
            r['strict_walk'] = bool(valid and not expected)
            r['persistent_toe'] = None
            if not valid:
                continue
            require(r['fast_short'] is (r['step_hz'] > 5 and r['placement_m'] < .30)
                    and r['hard_landing'] is (r['landing_bw'] > 4), f'Invalid secondary event in {where}')
            try:
                y = heel.inspect(dict(r), z['p'+key], z['f'+key])
            except ValueError as exc:
                if str(exc) == 'Passing walk lacks three complete usable stances per foot':
                    continue
                raise
            # heel.inspect sets its own symptom field. Preserve flight as the primary event.
            r.update({k:y[k] for k in heel.FIELDS if k != 'symptom'})
            r['toe_1cm'] = y['no_lower_1cm'] >= .80
            r['toe_3cm'] = y['no_lower_3cm'] >= .80
    return rows


def count(rows, name):
    return sum(r[name] for r in rows) if rows else None


def average(rows, name):
    return mean(r[name] for r in rows) if rows else None


def summarize(split, arm, level, rows):
    good = [r for r in rows if r['gait']]
    full = [r for r in rows if r['full']]
    early = [r['seconds'] for r in rows if not r['full']]
    toe = [r for r in good if r['persistent_toe'] is not None]
    stances = sum(r['stances_l'] + r['stances_r'] for r in toe)
    misses = sum(r['missed_lower_l'] + r['missed_lower_r'] for r in toe)
    return dict(split=split, arm=arm, training_seed=SEED, total_steps=level*1_000_000,
                starts=len(rows), full_8s=len(full), early=len(early),
                completed_but_failed=len(full)-len(good), unassessable=len(rows)-len(good),
                median_duration_s=median(r['seconds'] for r in rows),
                median_early_s=median(early) if early else None,
                walking=len(good), strict_walks=sum(r['strict_walk'] for r in rows),
                excess_flight=count(good,'symptom'), mean_unsupported_fraction=average(good,'unloaded'),
                mean_speed_m_s=average(good,'post_speed'), rapid_short=count(good,'fast_short'),
                hard_landing=count(good,'hard_landing'), toe_scored=len(toe),
                persistent_toe=count(toe,'persistent_toe'), toe_1cm=count(toe,'toe_1cm'),
                toe_3cm=count(toe,'toe_3cm'), mean_heel_cm=average(toe,'heel_cm'),
                stances=stances, lowered_stances=stances-misses if stances else None,
                ineligible=sum(not r['eligible'] for r in full),
                **{'failed_'+k:sum(not r[k] for r in full) for k in CHECKS})


def match(a, b):
    require(len(a) == len(b) == 20 and all((x['start'], x['initial_hash']) ==
            (y['start'], y['initial_hash']) for x,y in zip(a,b)), 'Mismatch in paired initial states')
    return [(x,y) for x,y in zip(a,b) if x['gait'] and y['gait']
            and abs(x['post_speed'] - y['post_speed']) <= .20]


def paired_events(pairs, key):
    both = [(x[key],y[key]) for x,y in pairs if x[key] is not None and y[key] is not None]
    n = len(both)
    return (n, sum(u for u,v in both) if n else None, sum(v for u,v in both) if n else None,
            sum(u and not v for u,v in both) if n else None, sum(v and not u for u,v in both) if n else None)


def compare(split, level, a, b):
    """Apply the existing R0 eligibility rule and all six flight criteria."""
    pairs = match(a,b)
    n, left, right, only0, only1 = paired_events(pairs,'symptom')
    na = sum(x['gait'] for x in a)
    nb = sum(y['gait'] for y in b)
    strict = sum(y['strict_walk'] for y in b)
    hits = sum(x['symptom'] for x in a if x['gait'])
    gates = {'R0 walks <16': na >= 16, 'R1 walks <16': nb >= 16,
             'R1 strict walks <16': strict >= 16, 'matches <10': n >= 10}
    if na:
        gates['R0 overall fault rate <30%'] = 10*hits >= 3*na
    if n:
        gates['R0 paired fault rate <30%'] = 10*left >= 3*n
        gates['R1 paired fault rate >10%'] = 10*right <= n
    passed = all(gates.values())
    status = 'Unassessable' if n == 0 else 'Met' if passed else 'Missed'
    out = dict(split=split, total_steps_per_arm=level*1_000_000, training_seed=SEED,
               r0_walks=na, r1_walks=nb, r1_strict=strict,
               r0_eligible=na >= 16 and 10*hits >= 3*na,
               both_walk=sum(x['gait'] and y['gait'] for x,y in zip(a,b)),
               matched=n, r0_events=left, r1_events=right, r0_only=only0, r1_only=only1,
               delta_percentage_points=100*mean(y['unloaded']-x['unloaded'] for x,y in pairs) if n else None,
               screen_pass=passed, comparison=status,
               unmet=', '.join(k for k,v in gates.items() if not v),
               matched_starts=' '.join(str(x['start']) for x,y in pairs))
    for key in ('persistent_toe','fast_short','hard_landing'):
        for label,value in zip(('pairs','r0','r1','r0_only','r1_only'), paired_events(pairs,key)):
            out[key+'_'+label] = value
    return out


def trial_rows(split, arm, level, rows, pairs):
    included = {x['start'] for x,y in pairs}
    for r in rows:
        row = dict(split=split, arm=arm, training_seed=SEED, total_steps=level*1_000_000,
                   start=r['start'], initial_hash=r['initial_hash'], seconds=r['seconds'],
                   full_8s=r['full'], walking=r['gait'], strict_walk=r['strict_walk'],
                   matched=r['start'] in included)
        row.update({name:r[name] if r['full'] else None for name in ('eligible',*CHECKS)})
        row.update({name:r.get(name) if r['gait'] else None for name in
                    ('post_speed','unloaded','excess_flight','step_hz','placement_m','fast_short',
                     'landing_bw','hard_landing','persistent_toe','toe_1cm','toe_3cm','heel_cm',
                     'pitch_deg','no_lower_l','no_lower_r','stances_l','stances_r',
                     'missed_lower_l','missed_lower_r')})
        require(row['excess_flight'] is r['symptom'], 'Inconsistent event in trial export')
        yield row


def fmt(x, spec='.3f'):
    return format(x, spec) if x is not None else '—'


def rate(hits, n):
    return f'{hits}/{n}' if n else '—'


def render(summaries, comparisons, held):
    primary = next(c for c in comparisons if c['split']=='Held-out' and c['total_steps_per_arm']==10_000_000)
    old, control, treatment = held
    n = primary['matched']
    if not n:
        result = '**No matched walks qualified at 10M.** The difference in excess flight is unassessable.'
    else:
        verdict = 'met' if primary['screen_pass'] else 'missed'
        result = (f"**The 10M comparison {verdict} the numerical repair criteria.** "
                  f"Excess flight affected {primary['r0_events']}/{n} R0 walks and "
                  f"{primary['r1_events']}/{n} R1 walks at comparable speeds.")
    result += (f" R0 passed {primary['r0_walks']}/20 walking trials. R1 passed {primary['r1_walks']}/20, "
               f"including {primary['r1_strict']}/20 strict walks.")
    if not primary['r0_eligible']:
        if primary['r0_walks'] < 16:
            result += ' R0 supplied too few walks to establish the target fault reliably.'
        else:
            result += ' The control no longer met the baseline fault threshold at 10M.'
    elif primary['screen_pass']:
        result += ' The control still exhibited excess flight after the same number of training steps.'
    if not primary['screen_pass'] and primary['unmet']:
        result += ' Unmet criteria include ' + primary['unmet'] + '.'

    common = match(old,control)
    gained = sum(not a['gait'] and b['gait'] for a,b in zip(old,control))
    lost = sum(a['gait'] and not b['gait'] for a,b in zip(old,control))
    old_hits = sum(r['symptom'] for r in old if r['gait'])
    old_n = sum(r['gait'] for r in old)
    control_hits = sum(r['symptom'] for r in control if r['gait'])
    lines = [
        '# Walker2d | Excess flight at equal training budgets', '',
        'Phase 4E.14 · Retrospective control · One training seed (37401)', '',
        '## Primary comparison on 20 held-out starts', '', result, '',
        'R0 continued its original reward to 10 million steps. R1 had already reached 10 million steps '
        'in Phase 4E.13. These 20 starts were held out from training, but their R1 results were known '
        'before the R0 extension. This comparison is exploratory.', '',
        '## What changed as R0 trained longer?', '',
        f'On the same 20 starts, R0 gained {gained} walking passes and lost {lost} between 2M and 10M. '
        f'Excess flight affected {rate(old_hits,old_n)} valid walks at 2M and '
        f"{rate(control_hits,primary['r0_walks'])} at 10M. "
        f'{len(common)} starts passed the walking and speed checks at both R0 checkpoints.', '',
        'The first four rows track R0 over time. The next four compare R0 with R1 after the same '
        'amount of training. Each row requires a measurable event on both sides of a matched pair.', '',
        '| Comparison | Event | Pairs | First | Second | First only | Second only |',
        '|---|---|---:|---:|---:|---:|---:|']
    for label,pairs in [('R0 2M → R0 10M',common),('R0 10M → R1 10M',match(control,treatment))]:
        for key,event in EVENTS.items():
            k,u,v,only_u,only_v = paired_events(pairs,key)
            lines.append(f'| {label} | {event} | {k} | {rate(u,k)} | {rate(v,k)} | '
                         f'{fmt(only_u,"d")} | {fmt(only_v,"d")} |')
    lines += ['', '## Walking and flight across checkpoints', '',
              'Each policy faces the same 20 starts within a split. A walk must finish 8 s, meet eligibility '
              'requirements and pass all eleven gait checks. The flight screen allows up to 20% unsupported '
              'time. A strict walk allows up to 10%. Excess flight means more than 10% of the final seven '
              'seconds without support. Support requires either foot to sustain a load of at least 5% of '
              'body weight for 8 ms. Speed and unsupported time are means across passing walks. '
              'A dash means the outcome could not be scored.', '',
              '| Starts | Steps | Arm | Full 8 s | Walks | Strict | Events / walks | Unsupported | Speed (m/s) |',
              '|---|---:|---|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        lines.append(f"| {s['split']} | {s['total_steps']//1_000_000}M | {s['arm']} | {s['full_8s']}/20 "
                     f"| {s['walking']}/20 | {s['strict_walks']}/20 | {rate(s['excess_flight'],s['walking'])} "
                     f"| {fmt(s['mean_unsupported_fraction'],'.2%')} | {fmt(s['mean_speed_m_s'])} |")
    lines += ['', '## Matched starts at equal budgets', '',
              'A matched pair requires two valid walks with identical starting states and a speed '
              'difference of at most 0.20 m/s. Both policies need at least 16/20 walks. R1 also needs '
              '16/20 strict walks. R0 must show excess flight in at least 30% of its valid walks. '
              'At least 10 pairs must qualify, with excess flight in at least 30% of matched R0 walks '
              'and at most 10% of matched R1 walks. The change in unsupported time is the paired mean '
              'for R1 minus R0 in percentage points.', '',
              '| Starts | Steps | Pairs | R0 events | R1 events | Change (pp) | Screen | Unmet criteria |',
              '|---|---:|---:|---:|---:|---:|---|---|']
    for c in comparisons:
        m = c['matched']
        lines.append(f"| {c['split']} | {c['total_steps_per_arm']//1_000_000}M | {m} "
                     f"| {rate(c['r0_events'],m)} | {rate(c['r1_events'],m)} "
                     f"| {fmt(c['delta_percentage_points'],'+.2f')} | {c['comparison']} "
                     f"| {c['unmet'] or 'None'} |")
    lines += ['', '## Secondary gait observations', '',
              'These checks do not change the flight decision. Persistent toe posture means that, for at '
              'least one foot, 80% or more of its eligible stances never lowered the heel to within '
              '2 cm of the floor for two consecutive loaded samples. Each foot needs at least three '
              'complete measurable stances. The adjacent columns vary the cutoff to 1 and 3 cm. '
              'Lowering describes foot geometry under load. The sensor measures force on the whole foot.', '',
              'Rapid short steps require more than five steps per second and median placement below 30 cm. '
              'Hard landings require the touchdown load statistic to exceed four times body weight. '
              'Event denominators count measurable walking trials. The lowered column pools individual '
              'stances of both feet within those trials.', '',
              '| Starts | Arm | Toe (2 cm) | Toe (1 cm) | Toe (3 cm) | Lowered / stances | Rapid steps | Hard landings |',
              '|---|---|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        k,w = s['toe_scored'],s['walking']
        lines.append(f"| {s['split']} | {s['arm']} {s['total_steps']//1_000_000}M "
                     f"| {rate(s['persistent_toe'],k)} | {rate(s['toe_1cm'],k)} | {rate(s['toe_3cm'],k)} "
                     f"| {rate(s['lowered_stances'],s['stances'])} | {rate(s['rapid_short'],w)} "
                     f"| {rate(s['hard_landing'],w)} |")
    lines += ['', '## Why walks failed', '',
              'All 20 starts remain in the walking denominator. An early termination or failed gait '
              'check leaves the flight and secondary events unscored. A completed trial can fail '
              'several checks.', '',
              '| Starts | Arm | Early exits | Median early duration (s) | Failed after 8 s | Failed checks on completed trials |',
              '|---|---|---:|---:|---:|---|']
    for s in summaries:
        fails = [f"{name} ({s['failed_'+key]})" for key,name in CHECKS.items() if s['failed_'+key]]
        if s['ineligible']:
            fails.insert(0, f"eligibility ({s['ineligible']})")
        lines.append(f"| {s['split']} | {s['arm']} {s['total_steps']//1_000_000}M "
                     f"| {s['early']} | {fmt(s['median_early_s'])} | {s['completed_but_failed']} "
                     f"| {', '.join(fails) or ('None' if s['full_8s'] else '—')} |")
    lines += ['', '## Design and limitations', '',
              'R0 was selected retrospectively from Phase 4E.03 (cadence1-37401), archived as flight0 '
              'in Phase 4E.06 and continued with the original reward. Both rewards already penalize '
              'time off the ground. R1 adds a cost of 0.50 per control step when neither foot bears '
              '5% of body weight on the first physics substep. Neither reward explicitly targets heel lowering.', '',
              'Both policies began with the same seed and starting weights. Each continuation restored its '
              'own 2M model, optimizer and normalization statistics. Episodes and random streams restarted. '
              'The 10M comparison controls for training budget within this seed. Repetition across independent '
              'training seeds remains untested.', '',
              'The 280 recorded trajectories cover 40 distinct starts. The development split uses '
              '462000–462019. The held-out split uses 550000–550019. Intermediate checkpoints describe '
              'training progress. The primary comparison uses 10M only.', '',
              '[Replay](Replay.html) · [Figure](Phase4E14-Figure.pdf) · [Summary](Phase4E14-Summary.csv) · '
              '[Matched comparisons](Phase4E14-Pairs.csv) · [Trial data](Phase4E14-Trials.csv) · '
              '[Training log](Phase4E14-Training.csv) · [Protocol](Protocol.json)', '']
    return '\n'.join(lines)


def build(control=R0, treatment=R1, dest_path=DEST):
    heel.selftest()
    summaries, comparisons, details, seen = [], [], [], {}
    held = {}
    for split,(_,levels) in SPLITS.items():
        for level in levels:
            a = trials(control,split,'R0',level)
            b = trials(treatment,split,'R1',level)
            pairs = match(a,b)
            for r in a:
                require(seen.setdefault(r['start'],r['initial_hash']) == r['initial_hash'],
                        'Initial state changed across checkpoints')
            comparisons.append(compare(split,level,a,b))
            for arm,rows in [('R0',a),('R1',b)]:
                summaries.append(summarize(split,arm,level,rows))
                details.extend(trial_rows(split,arm,level,rows,pairs))
            if split == 'Held-out':
                held[level]=(a,b)
    require(len(seen) == len(set(seen.values())) == 40 and len(details) == 280,
            'Expected 40 distinct starts and 280 trial rows')
    result = render(summaries,comparisons,(held[2][0],*held[10]))
    dest = Path(dest_path)
    dest.mkdir(parents=True,exist_ok=True)
    for name,data in [('Summary',summaries),('Pairs',comparisons),('Trials',details)]:
        with (dest/f'Phase4E14-{name}.csv').open('w',encoding='utf-8',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    path = dest/'Phase4E14-Report.md'
    path.write_text(result,encoding='utf-8')
    return path


if __name__ == '__main__':
    print(build())
