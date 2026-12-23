"""Summarize the verified Phase 4E.13 score archive. Standard library only."""
import csv
import json
import math
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
FOLDER = HERE / 'archive/results/p4e13'
DEST = HERE.parents[2] / 'outputs/Train5080/Phase4E13'
SEED = 37401
SPLITS = {'Held-out': (550000, (2, 10)), 'Development': (462000, (2, 4, 6, 8, 10))}
CHECKS = dict(pace='pace', upright='torso tilt', ground='unsupported time >20%',
              balanced='load balance', alternating='alternation', low_slip='slip',
              drag_ok='foot drag', period_ok='step timing', lead_ok='alternating lead',
              symmetry_ok='symmetry', clearance_ok='foot clearance')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def trials(folder, split, arm, level):
    suffix = '-hold' if split == 'Held-out' else ''
    tag = f's{SEED}-flight{arm[-1]}-{level}M{suffix}'
    scores = json.loads((folder / 'diagnostics' / (tag + '.scores.json')).read_bytes())
    first = SPLITS[split][0]
    rows = sorted(scores['episodes'], key=lambda r: r['start'])
    require(scores['label'] == tag and [r['start'] for r in rows] == list(range(first, first+20))
            and len({r['initial_hash'] for r in rows}) == 20, f'Wrong evaluation set {tag}')
    for r in rows:
        where = f"{tag} start {r['start']}"
        require(0 < r['steps'] <= 1000 and math.isclose(r['seconds'], r['steps']*.008)
                and r['full'] == (r['truncated'] and not r['terminated'])
                and (not r['full'] or r['steps'] == 1000), f'Invalid duration in {where}')
        valid = r['full'] and r['eligible'] and all(r[k] for k in CHECKS)
        require(r['gait'] is valid, f'Invalid walking label in {where}')
        if r['full']:
            require(0 <= r['unloaded'] <= 1 and r['ground'] == (r['unloaded'] <= .20)
                    and math.isfinite(r['post_speed']), f'Invalid measurement in {where}')
        expected = r['unloaded'] > .10 if valid else None
        require(r['symptom'] is expected, f'Invalid event in {where}')
    return rows


def summarize(split, arm, level, rows):
    good = [r for r in rows if r['gait']]
    full = [r for r in rows if r['full']]
    early = [r['seconds'] for r in rows if not r['full']]
    n = len(good)
    bilateral = [sorted((r['step_l'],r['step_r'])) for r in full
                 if r.get('step_l') is not None and r.get('step_r') is not None]
    return dict(split=split, arm=arm, training_seed=SEED, total_steps=level*1_000_000,
                starts=len(rows), full_8s=len(full), early=len(early),
                completed_but_failed=len(full)-n, unassessable=len(rows)-n,
                median_duration_s=median(r['seconds'] for r in rows),
                median_early_s=median(early) if early else None,
                walking=n, strict_walks=sum(r['unloaded'] <= .10 for r in good),
                excess_flight=sum(r['symptom'] for r in good) if n else None,
                mean_unsupported_fraction=mean(r['unloaded'] for r in good) if n else None,
                mean_speed_m_s=mean(r['post_speed'] for r in good) if n else None,
                bilateral_n=len(bilateral),
                shorter_cm=100*mean(x for x,y in bilateral) if bilateral else None,
                longer_cm=100*mean(y for x,y in bilateral) if bilateral else None,
                below_15cm=sum(x<.15 for x,y in bilateral) if bilateral else None,
                ineligible=sum(not r['eligible'] for r in full),
                **{'failed_'+k:sum(not r[k] for r in full) for k in CHECKS})


def match(a, b):
    require(len(a) == len(b) == 20 and all((x['start'], x['initial_hash']) ==
            (y['start'], y['initial_hash']) for x,y in zip(a,b)), 'Mismatch in paired initial states')
    return [(x,y) for x,y in zip(a,b) if x['gait'] and y['gait']
            and abs(x['post_speed'] - y['post_speed']) <= .20]


def compare(split, level, a, b):
    """Apply the original flight rules to the same-start pairs in either split."""
    pairs = match(a, b)
    n = len(pairs)
    left = sum(x['symptom'] for x,y in pairs) if n else None
    right = sum(y['symptom'] for x,y in pairs) if n else None
    na = sum(x['gait'] for x in a)
    nb = sum(y['gait'] for y in b)
    strict = sum(y['gait'] and y['unloaded'] <= .10 for y in b)
    # The old pilot required an eligible R0 on all valid walks before testing paired rates.
    gates = {'R0 walks <16': na >= 16, 'R1 walks <16': nb >= 16,
             'R1 strict walks <16': strict >= 16, 'matches <10': n >= 10}
    if na:
        gates['R0 overall fault rate <30%'] = 10*sum(x['symptom'] for x in a if x['gait']) >= 3*na
    if n:
        gates['R0 paired fault rate <30%'] = 10*left >= 3*n
        gates['R1 paired fault rate >10%'] = 10*right <= n
    passed = all(gates.values())
    status = 'Unassessable' if n == 0 else 'Met' if passed else 'Missed'
    return dict(split=split, r1_steps=level*1_000_000, r0_walks=na, r1_walks=nb,
                r1_strict=strict, matched=n, r0_events=left, r1_events=right,
                resolved=sum(x['symptom'] and not y['symptom'] for x,y in pairs) if n else None,
                new=sum(y['symptom'] and not x['symptom'] for x,y in pairs) if n else None,
                delta_percentage_points=100*mean(y['unloaded']-x['unloaded'] for x,y in pairs) if n else None,
                screen_pass=passed, comparison=status,
                unmet=', '.join(k for k,v in gates.items() if not v),
                matched_starts=' '.join(str(x['start']) for x,y in pairs))


def fmt(x, spec='.3f'):
    return format(x, spec) if x is not None else '—'


def rate(hits, n):
    return f'{hits}/{n}' if n else '—'


def render(summaries, comparisons, held):
    endpoint = next(r for r in comparisons if r['split']=='Held-out' and r['r1_steps']==10_000_000)
    old, new = held
    n = endpoint['matched']
    verdict = 'met' if endpoint['screen_pass'] else 'missed'
    result = (f"**R1 {verdict} the numerical screen at 10M.** It passed {endpoint['r1_walks']}/20 walking "
              f"trials and {endpoint['r1_strict']}/20 strict trials on the held-out starts. ")
    if n:
        result += (f"Among {n} speed-matched pairs, {endpoint['r0_events']} R0 walks and "
                   f"{endpoint['r1_events']} R1 walks showed excess flight.")
    else:
        result += 'No speed-matched pair qualified. The repair effect is unassessable.'
    old_n = sum(r['gait'] for r in old)
    gained = sum(not x['gait'] and y['gait'] for x,y in zip(old,new))
    lost = sum(x['gait'] and not y['gait'] for x,y in zip(old,new))
    lines = [
        '# Walker2d | Excess flight after extended training', '',
        'Phase 4E.13 · Exploratory continuation · Training seed 37401', '', result, '',
        f'On the same 20 held-out starts, R1 passed {old_n}/20 walks at 2M. '
        f'At 10M it gained {gained} passes and lost {lost}. These counts include every start.', '',
        '## Walking and flight', '',
        'Each row covers 20 starts. Walking requires a full 8 s, eligibility and all eleven checks. '
        'The flight screen allows up to 20% unsupported time. Strict walks allow up to 10%. '
        'An event means more than 10% unsupported time during the final 7 s. '
        'The scoring code samples each foot at 500 Hz and counts support when either foot bears at least '
        '5% of body weight for at least 8 ms. '
        'Speed and unsupported time are means over passing walks only. A dash means unassessable.', '',
        '| Starts | Policy | Full | Walks | Strict | Events / walks | Unsupported | Speed (m/s) | Median duration (s) |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        name = f"{s['arm']} {s['total_steps']//1_000_000}M"
        lines.append(f"| {s['split']} | {name} | {s['full_8s']}/20 | {s['walking']}/20 | {s['strict_walks']}/20 "
                     f"| {rate(s['excess_flight'],s['walking'])} | {fmt(s['mean_unsupported_fraction'],'.2%')} "
                     f"| {fmt(s['mean_speed_m_s'])} | {fmt(s['median_duration_s'])} |")
    lines += ['', '## Matched comparisons with frozen R0 at 2M', '',
              'Both policies must walk from the same start with speeds within 0.20 m/s. '
              'R0 must show the fault on at least 30% of its valid walks. Each policy needs at least 16 walks '
              'and R1 needs at least 16 strict walks. At least 10 matched pairs must show aggregate event rates '
              'of ≥30% for R0 and ≤10% for R1. The change in unsupported time is R1 minus R0 in percentage points.', '',
              '| Starts | R1 | Pairs | R0 events | R1 events | Change (pp) | Comparison | Unmet criteria |',
              '|---|---|---:|---:|---:|---:|---|---|']
    for c in comparisons:
        n = c['matched']
        lines.append(f"| {c['split']} | {c['r1_steps']//1_000_000}M | {n} | {rate(c['r0_events'],n)} "
                     f"| {rate(c['r1_events'],n)} | {fmt(c['delta_percentage_points'],'+.2f')} "
                     f"| {c['comparison']} | {c['unmet'] or 'None'} |")
    lines += ['', '## Why walks failed', '',
              'Each early termination and each completed trial that failed a walking check is unscored for '
              'excess flight. A completed trial can fail multiple checks.', '',
              '| Starts | Policy | Early | Median early duration (s) | Completed but failed | Failed checks on completed trials |',
              '|---|---|---:|---:|---:|---|']
    for s in summaries:
        fails = [f"{name} ({s['failed_'+k]})" for k,name in CHECKS.items() if s['failed_'+k]]
        if s['ineligible']:
            fails.insert(0, f"eligibility ({s['ineligible']})")
        lines.append(f"| {s['split']} | {s['arm']} {s['total_steps']//1_000_000}M "
                     f"| {s['early']} | {fmt(s['median_early_s'])} | {s['completed_but_failed']} "
                     f"| {', '.join(fails) or ('None' if s['full_8s'] else '—')} |")
    lines += ['', '## Foot placement on completed trials', '',
              'For each foot, measure the median forward separation at touchdown. Separate the shorter and longer sides within each trial, then average each across trials. A different foot can lead in each trial. The symmetry check requires both medians to reach 15 cm and the gap to be at most 25% of their average, along with sufficient forward placements. These diagnostic rows include completed trials that failed the walking checks.', '',
              '| Starts | Policy | Measurable trials | Shorter side (cm) | Longer side (cm) | Shorter side below 15 cm |',
              '|---|---|---:|---:|---:|---:|']
    for s in summaries:
        if s['bilateral_n']:
            lines.append(f"| {s['split']} | {s['arm']} {s['total_steps']//1_000_000}M | {s['bilateral_n']} "
                         f"| {s['shorter_cm']:.1f} | {s['longer_cm']:.1f} | {s['below_15cm']} |")
    lines += ['', '## Scope', '',
              'The original starts 462000–462019 track development. The held-out starts 550000–550019 '
              'compare the original policies with the prespecified 10M endpoint. These 180 trajectories '
              'cover 40 distinct starts and one training seed.', '',
              'R1 resumed from its Phase 4E.6 checkpoint at 2M with the same reward, policy, optimizer state and normalization statistics. '
              'Its reward charges 0.50 per control step if neither foot bears 5% of body weight on the first physics substep. '
              'Episodes and random streams restarted. R0 remains the retrospectively selected 2M reference. '
              'The unequal budgets prevent isolating the reward effect. Independent training seeds would be '
              'needed to assess repeatability.', '',
              '[Evaluation summary](Phase4E13-Summary.csv) · [Matched comparisons](Phase4E13-Pairs.csv) · [Secondary gait measures](Secondary-Gait-Measures.md) · [Replay](Replay.html)', '']
    return '\n'.join(lines)


def build(folder=FOLDER, dest_path=DEST):
    folder, dest = Path(folder), Path(dest_path)
    summaries, comparisons, hashes = [], [], set()
    for split, (_, levels) in SPLITS.items():
        baseline = trials(folder, split, 'R0', 2)
        states = {x['initial_hash'] for x in baseline}
        require(states.isdisjoint(hashes), 'Overlapping development and held-out states')
        hashes.update(states)
        summaries.append(summarize(split, 'R0', 2, baseline))
        for level in levels:
            rows = trials(folder, split, 'R1', level)
            summaries.append(summarize(split, 'R1', level, rows))
            comparisons.append(compare(split, level, baseline, rows))
            if split == 'Held-out':
                if level == 2:
                    old = rows
                else:
                    held = (old, rows)
    report = render(summaries, comparisons, held)
    dest.mkdir(parents=True, exist_ok=True)
    for name, data in [('Summary', summaries), ('Pairs', comparisons)]:
        with (dest / f'Phase4E13-{name}.csv').open('w', encoding='utf-8', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    path = dest / 'Phase4E13-Report.md'
    path.write_text(report, encoding='utf-8')
    return path


if __name__ == '__main__':
    print(build())
