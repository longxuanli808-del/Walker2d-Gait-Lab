"""Phase 7 reporting after independent, blinded endpoint verification."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

ARMS = 'UCHF'
NAMES = {'Rapid': 'Rapid short steps', 'Toe': 'Persistent toe walking'}


def _read_arm(out, key, job):
    folder = out / 'blind' / key
    verified = json.loads((folder / 'verified.json').read_bytes())
    raw = (folder / 'score.json').read_bytes()
    assert sha256(raw).hexdigest() == verified['score_hash']
    score = json.loads(raw)
    assert score['track'] == job['track'] and score['commands'] is True
    assert all(score[k] == verified[k] for k in verified.keys() & score.keys())
    rows = score['rows']
    assert len(rows) == len(set(score['starts'])) == len(set(verified['initial_hashes'])) == 20
    assert [r['start'] for r in rows] == score['starts']
    assert [r['initial_hash'] for r in rows] == verified['initial_hashes']
    assert [r['order'] for r in rows] == [0, 1] * 10
    checked = [r for r in rows if _measured(r)]
    assert len(checked) == score['walking'] - score['unscored']
    assert sum(r['symptom'] for r in checked) == score['symptom_n']
    assert all(sum(r[k] for r in rows) == score[f] for k, f in
               [('gait', 'walking'), ('tracking', 'tracking'), ('joint', 'joint')])
    ck = json.loads((out / key / 'checkpoints.json').read_bytes())
    assert ck[-1]['steps'] == job['total']
    data = dict(verified, key=key, label=job['label'], final_weights=ck[-1]['weights'],
                measured=len(checked), event_rate=score['symptom_n']/len(checked) if checked else None,
                invalid_gait=20-score['walking'], joint_by_order=[
                    sum(r['joint'] for r in rows if r['order'] == i) for i in (0, 1)])
    return data, rows


def _measured(row):
    return row['gait'] and isinstance(row['symptom'], bool)


def _contrast(a, b):
    pairs = list(zip(a, b, strict=True))
    measured = [(x, y) for x, y in pairs if _measured(x) and _measured(y)]
    return dict(matched=len(measured),
                first_events=sum(x['symptom'] for x, y in measured),
                second_events=sum(y['symptom'] for x, y in measured),
                avoided=sum(not x['symptom'] and y['symptom'] for x, y in measured),
                added=sum(x['symptom'] and not y['symptom'] for x, y in measured),
                joint_gains=sum(x['joint'] and not y['joint'] for x, y in pairs),
                joint_losses=sum(y['joint'] and not x['joint'] for x, y in pairs))


def _number(x):
    return 'n/a' if x is None else f'{x:.4f}'


def _render(result):
    arms = result['arms']
    lines = [
        f"# Phase 7 | {NAMES[result['track']]}",
        '',
        f"Training seed {result['seed']} · {result['steps']:,} transitions per arm · "
        "20 matched evaluation starts with 10 per command order.",
        '',
        'U kept the repaired reward. C received current feedback. H added chronological repair history. '
        'F received the same history under structured headings.',
        '',
        '| Arm | Blind label | Walk /20 | Falls | Walk + speed /20 | Joint /20 | Slow-first /10 | Fast-first /10 | Events / scored walks | Missing | MAE (m/s) | Gap (m/s) | Repair | Overall |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|']
    for arm, a in arms.items():
        rate = 'n/a' if a['event_rate'] is None else f"{a['event_rate']:.1%}"
        lines.append(f"| {arm} | {a['label']} | {a['walking']} | {a['falls']} | {a['tracking']} | "
                     f"{a['joint']} | {a['joint_by_order'][0]} | {a['joint_by_order'][1]} | "
                     f"{a['symptom_n']}/{a['measured']} ({rate}) | {a['unscored']} | "
                     f"{_number(a['mae_m_s'])} | {_number(a['response_m_s'])} | {a['decision']} | "
                     f"{'Pass' if a['passed'] else 'Hold'} |")
    lines.extend(['', 'Speed means cover valid walks. A joint success requires valid gait, no target fault, '
                  'MAE at most 0.15 m/s and a fast-minus-slow response of at least 0.15 m/s. '
                  'The order columns count joint successes. Other symptoms are descriptive.',
                  '', 'A pass requires 16 joint successes and maintenance of the repair. '
                  'Fewer than 16 valid walks or incomplete fault measurements make recurrence unassessable. '
                  'An event rate of at most 10% indicates maintenance. At least 30% indicates recurrence. '
                  'Intermediate rates are ambiguous.',
                  '', '## Paired comparisons', '',
                  'Events use only starts with measurable walks in both arms. Joint gains and losses compare '
                  'the first arm with the second across all 20 starts.',
                  '', '| Contrast | Scored in both | First events | Second events | Avoided | Added | Joint gains | Joint losses |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for name, c in result['contrasts'].items():
        lines.append(f"| {name} | {c['matched']} | {c['first_events']} | {c['second_events']} | "
                     f"{c['avoided']} | {c['added']} | {c['joint_gains']} | {c['joint_losses']} |")
    lines.extend(['', '## Interpretation', ''])
    for name, c in result['contrasts'].items():
        if not c['matched']:
            msg = 'No paired walks had measurements in both arms.'
        elif any(arms[k]['decision'] == 'unassessable' for k in (name[0], name[-1])):
            msg = 'At least one arm lacks an assessable recurrence rate.'
        elif not c['second_events']:
            msg = 'The reference had no events on the shared walks, leaving no reduction to measure.'
        else:
            delta = c['first_events'] - c['second_events']
            msg = f"The first arm had {abs(delta)} {'more' if delta > 0 else 'fewer'} events on shared walks." if delta else 'Both had the same event count on shared walks.'
        lines.append(f'- {name} — {msg}')
    for pair in result['overlap']:
        lines.append(f"- {pair['pair']} shared {', '.join(pair['matches'])}. Treat these outcomes as dependent evidence.")
    lines.extend(['', 'This case uses one training seed. The paired starts measure variation in initial conditions. '
                  'They cannot establish robustness to different training seeds.'])
    return '\n'.join(lines) + '\n'


def finalize(out, track, jobs, assignment):
    out = Path(out)
    ids = [k for k, j in jobs.items() if j['track'] == track]
    assert track in NAMES and len(ids) == 4
    assert len({(jobs[k]['seed'], jobs[k]['total']) for k in ids}) == 1
    anonymous = {k: _read_arm(out, k, jobs[k]) for k in ids}
    for field in ('starts', 'initial_hashes'):
        assert all(data[field] == anonymous[ids[0]][0][field] for data, _ in anonymous.values())
    keys = {assignment[k]: k for k in ids}
    assert set(keys) == set(ARMS)
    arms = {a: anonymous[keys[a]][0] for a in ARMS}
    rows = {a: anonymous[keys[a]][1] for a in ARMS}
    contrasts = {f'{a} vs {b}': _contrast(rows[a], rows[b]) for a, b in ('FC', 'FH', 'CU')}
    overlap = []
    for a, b in combinations(ARMS, 2):
        matches = []
        if arms[a]['final_weights'] == arms[b]['final_weights']:
            matches.append('identical final policy weights')
        if arms[a]['trace_sha256'] == arms[b]['trace_sha256']:
            matches.append('identical trajectory files')
        if rows[a] == rows[b]:
            matches.append('identical trial records')
        if matches:
            overlap.append(dict(pair=f'{a} and {b}', matches=matches))
    result = dict(track=track, seed=jobs[ids[0]]['seed'], steps=jobs[ids[0]]['total'],
                  arms=arms, contrasts=contrasts, overlap=overlap)
    text = _render(result)
    raw = json.dumps(result, allow_nan=False, indent=2) + '\n'
    for ext, payload in ('.json', raw), ('.md', text):
        path = out / (track + ext)
        if path.exists():
            assert path.read_text(encoding='utf8') == payload
        else:
            with path.open('x', encoding='utf8') as f:
                f.write(payload)
    for k in ids:
        jobs[k]['arm'] = assignment[k]
    return result
