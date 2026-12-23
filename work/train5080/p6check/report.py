"""Read the frozen Phase 6 speed check scores and export paired, trial-level results."""
import csv
import io
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

WEB = Path(__file__).resolve().parents[3] / 'outputs/Train5080/Phase6-Check'
CASES = {'Rapid': (710002, 125), 'Toe': (840001, 200), 'Flight': (830002, 100)}
METRICS = ('mae_m_s', 'response_m_s')
FIELDS = ('start', 'initial_hash', 'order', 'steps', 'full', 'terminated', 'gait',
          'symptom', 'maintained', *METRICS, 'meets_speed', 'tracking', 'joint')


def check(test, context):
    if not test:
        raise ValueError(context)


def outcome(row):
    if not row['gait']:
        return 'gait'
    if row['symptom'] is None:
        return 'unmeasured'
    if row['symptom']:
        return 'fault'
    if row['mae_m_s'] > .15:
        return 'MAE'
    if row['response_m_s'] < .15:
        return 'gap'
    return 'joint'


def number(x, signed=False):
    if x is None:
        return '—'
    return format(x, '+.4f' if signed else '.4f')


def assess(data, case, baseline, path):
    rows = data['rows']
    panel = [(r['start'], r['initial_hash'], r['order']) for r in rows]
    check(data['track'] == case and data['commands'] and len(panel) == 20, path)
    check(len({s for s, _, _ in panel}) == len({h for _, h, _ in panel}) == 20, path)
    check([k for _, _, k in panel] == [0, 1] * 10, path)
    check(baseline is None or panel == baseline, f'Unpaired starts or cue order in {path}')
    valid = [r for r in rows if r['gait']]
    for r in rows:
        if r['gait']:
            check(r['full'] and all(math.isfinite(r[m]) for m in METRICS), path)
        tracking = r['gait'] and r['mae_m_s'] <= .15 and r['response_m_s'] >= .15
        check(r['tracking'] == tracking and r['joint'] == (outcome(r) == 'joint'), path)
    n = len(valid)
    missed = Counter(map(outcome, rows))
    counts = dict(walking=n, tracking=sum(r['tracking'] for r in rows), joint=missed['joint'],
                  symptom_n=missed['fault'], unscored=missed['unmeasured'])
    check(all(data[k] == v for k, v in counts.items()), f'Count mismatch in {path}')
    for k in METRICS:
        check(math.isclose(data[k], mean(r[k] for r in valid), abs_tol=1e-10)
              if valid else data[k] is None, f'Mean mismatch in {path}')
    assessable = n >= 16 and not missed['unmeasured']
    passed = assessable and missed['fault'] * 10 <= n and missed['joint'] >= 16
    verdict = 'Pass' if passed else ('Hold' if assessable else 'Hold*')
    return panel, missed, verdict


def paired(left, right):
    pairs = list(zip(left, right, strict=True))
    walks = [(a, b) for a, b in pairs if a['gait'] and b['gait']]
    def delta(k):
        return number(mean(b[k] - a[k] for a, b in walks) if walks else None, True)
    gained = sum(not a['joint'] and b['joint'] for a,b in pairs)
    lost = sum(a['joint'] and not b['joint'] for a,b in pairs)
    return f"{gained} | {lost} | {len(walks)} | {delta('mae_m_s')} | {delta('response_m_s')}"


def build(web):
    summary, counts, comparisons, passes = [], [], [], []
    buf = io.StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(('case', 'training_seed', 'arm', 'gain', 'setting', *FIELDS, 'first_outcome', 'trace_sha256'))
    for case, (seed, primary) in CASES.items():
        panel = None
        scores = {}
        for gain in dict.fromkeys((primary, 100)):
            setting = 'Primary' if gain == primary else 'Diagnostic'
            for arm in ('C', 'New'):
                path = web / case / f'{arm}-{gain}' / 'score.json'
                data = json.loads(path.read_bytes())
                panel, failed, verdict = assess(data, case, panel, path)
                scores[arm, gain] = data['rows']
                if arm == 'New' and gain == primary and verdict == 'Pass':
                    passes.append(case)
                label = f'{case} | {gain/100:g}× | {arm}'
                summary.append(f"| {label} | {data['walking']} | {data['tracking']} | {data['joint']} | "
                               f"{data['symptom_n']}/{data['walking']} | {number(data['mae_m_s'])} | "
                               f"{number(data['response_m_s'])} | {verdict} |")
                counts.append(f"| {label} | {failed['gait']} | {failed['fault']} | {failed['unmeasured']} | "
                              f"{failed['MAE']} | {failed['gap']} |")
                for r in data['rows']:
                    writer.writerow((case, seed, arm, gain/100, setting, *(r[k] for k in FIELDS),
                                     outcome(r), data['trace_sha256']))
            comparisons.append(f"| {case} | C → New at {gain/100:g}× | {paired(scores['C',gain], scores['New',gain])} |")
        if primary != 100:
            for arm in ('C','New'):
                comparisons.append(f"| {case} | {arm} at 1× → {primary/100:g}× | {paired(scores[arm,100],scores[arm,primary])} |")

    result = ', '.join(passes) if passes else 'none'
    lines = [
        '# Walker2d | Phase 6 speed check', '',
        f'**{len(passes)} of 3 new policies passed at the prespecified gain** ({result}). '
        'Primary gains were 1.25× for rapid short steps, 2× for persistent toe support and 1× for excessive flight. '
        'Other gains are diagnostic.', '',
        'Each case pairs a frozen 10M-step policy (New) with its archived control (C) on 20 fresh starts. '
        'Initial states and command order match within each case. Each order appears ten times. '
        'These are repeated trials under one fixed training seed per case. This screen tests the speed adjustments only.', '',
        '## Results', '',
        '| Case | Gain | Model | Walk /20 | Track /20 | Joint /20 | Fault / walk | MAE | Gap | Decision |',
        '|---|---:|---|---:|---:|---:|---:|---:|---:|---|', *summary, '',
        'Tracking requires valid walking, mean absolute speed error (MAE) ≤ 0.15 m/s and a fast-minus-slow speed gap ≥ 0.15 m/s on the same trial. '
        'Joint success also requires the original fault to be absent. MAE and gap are means over valid walks in m/s.', '',
        'A pass requires at least 16 joint successes, at least 16 valid walks, complete fault measurements and a target fault rate ≤ 10% of valid walks. '
        'Hold* means the fault rate cannot be assessed reliably.', '',
        '## Paired differences', '',
        '| Case | Comparison | Gained | Lost | Both walked | Δ MAE | Δ gap |',
        '|---|---|---:|---:|---:|---:|---:|', *comparisons, '',
        'Gained and lost count starts that changed joint outcome. Speed differences use right minus left in m/s only for starts with two valid walks.', '',
        '## Misses by first unmet criterion', '',
        '| Case | Gain | Model | Gait | Fault present | Fault unknown | MAE | Gap |',
        '|---|---:|---|---:|---:|---:|---:|---:|', *counts, '',
        'Each missed trial counts once, from left to right. [Trial records](Trials.csv) include all measured speed values and the original fault flag.', ''
    ]
    return '\n'.join(lines), buf.getvalue()


if __name__ == '__main__':
    md, csvdata = build(WEB)
    (WEB / 'Trials.csv').write_bytes(csvdata.encode('utf-8'))
    (WEB / 'Summary.md').write_bytes(md.encode('utf-8'))
    print(md)
