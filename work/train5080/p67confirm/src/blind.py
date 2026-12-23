"""Anonymous Phase 7 scoring, then a separate, deterministic reveal.

score() reads only the three files from each anonymous evaluation. Save its
return value before making the assignment available to unblind(). No routine
here loads a policy, a reward edit, or a training record.
"""
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np

import evaluate5


N = 20
TARGET = {'Rapid': 'fast_short', 'Toe': 'persistent_toe', 'Flight': 'excess_flight'}
EVENTS = (*TARGET.values(), 'hard_landing')
ARMS = ('U', 'C', 'H', 'F')
CONTRASTS = (('F', 'C'), ('F', 'H'), ('C', 'U'))
FILES = ('trajectories.npz', 'trajectories.json', 'score.json')


def _wire(data):
    return json.dumps(data, allow_nan=False, sort_keys=True, separators=(',', ':')).encode()


def _sha(data):
    return sha256(data).hexdigest()


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _verify_panels(panels):
    _check(len(panels) == 4, 'Expected four distinct anonymous IDs')
    first = next(iter(panels.values()))
    track = first['track']
    _check(track in TARGET, 'Unknown case')
    base = 54_000_000 + 10_000 * (list(TARGET).index(track) + 1)
    starts = list(range(base, base + N))
    hashes = [r['initial_hash'] for r in first['rows']]
    _check(len(set(hashes)) == N and all(re.fullmatch('[0-9a-f]{64}', h) for h in hashes),
           'Expected twenty distinct initial state hashes')
    for s in panels.values():
        _check(s['track'] == track and s['commands'] is True, 'Case or command input mismatch')
        _check(s['starts'] == starts and [r['start'] for r in s['rows']] == starts,
               'Incorrect held-out start panel')
        _check([r['initial_hash'] for r in s['rows']] == hashes, 'Initial states differ across fits')
        _check([r['order'] for r in s['rows']] == [0, 1] * 10, 'Incorrect command order')
    return track


def _initial_states(path, rows):
    # The original hash uses full-precision q and v. In addition to comparing
    # those hashes, check the initial states in the stored (rounded) arrays.
    h = sha256()
    with np.load(path, allow_pickle=False) as data:
        for row in rows:
            k, t = str(row['start']), row['steps']
            for tag, shape in [('p', (t+1, 9)), ('v', (t+1, 9)), ('a', (t, 6)),
                               ('r', (t,)), ('f', (4*t, 5)), ('x', (t+1,)), ('c', (t,))]:
                array = data[tag+k]
                _check(array.shape == shape and np.isfinite(array).all(), 'Invalid telemetry')
                if tag in ('p', 'v', 'x'):
                    h.update(array[0].tobytes())
    return h.hexdigest()


def score(paths):
    """Blind step. Recompute before comparing against the saved online score."""
    paths = list(map(Path, paths))
    _check(len(paths) == len({p.name for p in paths}) == 4, 'Expected four different ID folders')
    results = {}
    for folder in sorted(paths, key=lambda p: p.name):
        _check({p.name for p in folder.iterdir()} == set(FILES), 'Unexpected blind folder contents')
        _check(all((folder/f).is_file() and not (folder/f).is_symlink() for f in FILES),
               'Expected regular blind input files')
        digests = {f: _sha((folder/f).read_bytes()) for f in FILES}
        # This also validates every recorded command, position and file checksum.
        fresh = evaluate5.rescore(folder)
        online = json.loads((folder/'score.json').read_bytes())
        _check(_wire(fresh) == _wire(online), f'Score discrepancy for {folder.name}')
        state_hash = _initial_states(folder/'trajectories.npz', fresh['rows'])
        _check(fresh['trace_sha256'] == digests[FILES[0]] and
               all(_sha((folder/f).read_bytes()) == digests[f] for f in FILES),
               'Evaluation changed during scoring')
        results[folder.name] = dict(fresh, blind_id=folder.name, file_sha256=digests,
                                    initial_states_sha256=state_hash)
    _verify_panels(results)
    _check(len({r['initial_states_sha256'] for r in results.values()}) == 1,
           'Different initial states in trajectory arrays')
    return results


def _panel(s):
    rows = s['rows']
    good = [r for r in rows if r['gait']]
    n = len(good)
    missing = sum(r['symptom'] is None for r in good)
    events = sum(r['symptom'] is True for r in good)
    _check(all((r['symptom'] is r[TARGET[s['track']]] if r['gait'] else r['symptom'] is None)
               and r['tracking'] == (r['gait'] and r['meets_speed'])
               and r['joint'] == (r['tracking'] and r['symptom'] is False)
               for r in rows), 'Invalid trial flags')
    counts = dict(total=N, walking=n, unscored=missing, symptom_n=events,
                  maintained=n-missing-events, full=sum(r['full'] for r in rows),
                  falls=sum(r['terminated'] for r in rows), early=sum(not r['full'] for r in rows),
                  strict_walks=sum(r['strict_walk'] for r in rows),
                  tracking=sum(r['tracking'] for r in rows), joint=sum(r['joint'] for r in rows))
    rate = events/n if n and not missing else None
    _check(all(s[k] == v for k,v in counts.items()) and s['rate'] == rate,
           'Invalid panel totals')
    reasons = []
    if n < 16:
        reasons.append('fewer than 16 valid walks')
    if missing:
        reasons.append('missing target measurement on a valid walk')
    if reasons:
        decision = 'unassessable'
    elif 10 * events <= n:
        decision = 'maintained'
    elif 10 * events >= 3 * n:
        decision = 'recurrence'
    else:
        decision = 'ambiguous'
    other = {k: dict(events=sum(r.get(k) is True for r in good),
                     measured=sum(r.get(k) is not None for r in good))
             for k in EVENTS if k != TARGET[s['track']]}
    return dict(s, decision=decision, reasons=reasons, invalid=N-n, other=other,
                joint_success=decision == 'maintained' and counts['joint'] >= 16,
                event_floor=not reasons and events == 0,
                # Extremes only. Never assign a negative label to invalid walks.
                all_start_event_bounds=[events/N, (events+N-n+missing)/N])


def _delta(pairs, key):
    a = sum(x[key] for x,y in pairs)
    b = sum(y[key] for x,y in pairs)
    return dict(n=len(pairs), left=a, right=b, difference=a-b,
                rate_difference=(a-b)/len(pairs) if pairs else None,
                left_only=sum(x[key] and not y[key] for x,y in pairs),
                right_only=sum(y[key] and not x[key] for x,y in pairs))


def _pair(left, right):
    pairs = list(zip(left['rows'], right['rows']))
    valid = [(x,y) for x,y in pairs if x['gait'] and y['gait']]
    measured = [(x,y) for x,y in valid if x['symptom'] is not None and y['symptom'] is not None]
    low, high = left['all_start_event_bounds']
    lo, hi = right['all_start_event_bounds']
    return dict(left_id=left['blind_id'], right_id=right['blind_id'],
                paired_valid=len(valid), missing_pairs=len(valid)-len(measured),
                event=_delta(measured, 'symptom'), walking=_delta(pairs, 'gait'),
                tracking=_delta(pairs, 'tracking'), joint=_delta(pairs, 'joint'),
                joint_success=int(left['joint_success']) - int(right['joint_success']),
                all_start_event_difference_bounds=[low-hi, high-lo],
                unassessable=any(a['decision'] == 'unassessable' for a in (left,right)),
                reference_at_floor=right['event_floor'],
                reference_maintained=right['decision'] == 'maintained')


def _pct(v):
    return 'n/a' if v is None else f'{100*v:.1f}%'


def _signed(d):
    if not d['n']:
        return 'n/a (0 pairs)'
    return f"{d['left']} vs {d['right']} of {d['n']} ({d['rate_difference']*100:+.1f} pp)"


def _report(result):
    lines = [f"# {result['track']} | Held-out recurrence check", '',
             'One fixed training seed per condition. The 20 shared starts are repeated trials. '
             'These estimates describe the selected case only.', '',
             'U uses the unchanged reward. C uses current evidence. H adds narrative history. '
             'F structures the same history under headings.', '',
             '| Arm | Blind ID | Full | Falls | Walks | Strict | Event / valid | Missing | '
             'Event-free walks | Tracking | Joint trials | Repair | Joint pass |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|']
    notes = []
    for name, s in result['arms'].items():
        measured = s['walking']-s['unscored']
        events = f"{s['symptom_n']}/{measured} measured" if s['unscored'] else (
            f"{s['symptom_n']}/{measured} ({_pct(s['rate'])})" if measured else 'n/a')
        lines.append(f"| {name} | {s['blind_id']} | {s['full']} | {s['falls']} | {s['walking']} "
                     f"| {s['strict_walks']} | {events} | {s['unscored']} | {s['maintained']} "
                     f"| {s['tracking']} | {s['joint']} | {s['decision']} | "
                     f"{'Yes' if s['joint_success'] else 'No'} |")
        if s['reasons']:
            notes.append(f"* {name} is unassessable because of " + ' and '.join(s['reasons']) + '.')
        elif s['event_floor']:
            notes.append(f"* {name} is at the observed event floor. No further reduction is measurable.")
    lines += ['', 'Counts use 20 trials per condition. The event rate uses valid walks only. '
              'Fewer than 16 walks or a missing target on a valid walk makes recurrence unassessable. '
              'Maintenance requires ≤10% and recurrence requires ≥30%. Intermediate rates are ambiguous. '
              'Invalid walks give no evidence of fault absence.', '',
              'Tracking requires walking, speed MAE ≤0.15 m/s and response ≥0.15 m/s. '
              'Joint trials also require absence of the original fault. A joint pass requires a '
              'maintained repair and at least 16 joint trials.', '']
    if result['track'] == 'Flight':
        lines += ['Flight allows up to 20% unsupported time for gait and flags more than 10% '
                  'as the original fault. Strict walks use the 10% ceiling.', '']
    lines.extend(notes)
    lines += ['', '## Matched differences', '',
              'Counts show the first arm versus the second. Differences are first minus second '
              'in percentage points. Events use only pairs with two measured valid walks. '
              'Other outcomes keep all starts.', '',
              '| Pair | Valid pairs | Events | Walking | Tracking | Joint trials | Joint pass difference |',
              '|---|---:|---|---|---|---|---:|']
    for k,p in result['paired'].items():
        lines.append(f"| {k} | {p['paired_valid']} | {_signed(p['event'])} | {_signed(p['walking'])} "
                     f"| {_signed(p['tracking'])} | {_signed(p['joint'])} | {p['joint_success']:+d} |")
    lines += ['', 'A difference involving an unassessable arm is descriptive only. '
              'When the reference already maintains its repair, fewer events cannot improve its '
              'maintenance classification.', '', '## Sensitivity to missing outcomes', '',
              'The ranges below allow each invalid or unmeasured start to take either event label. '
              'They use all 20 starts and leave the conditional decision unchanged.', '']
    for k,p in result['paired'].items():
        lo, hi = p['all_start_event_difference_bounds']
        lines.append(f"* {k} ranges from {100*lo:+.1f} to {100*hi:+.1f} percentage points.")
    lines += ['', '## Other symptoms', '', 'Counts use measured valid walks. '
              'These symptoms do not affect the decision.', '']
    for name,s in result['arms'].items():
        items = [k.replace('_',' ') + (f" {v['events']}/{v['measured']}" if v['measured'] else ' n/a')
                 for k,v in s['other'].items()]
        lines.append(f"* {name} recorded " + ', '.join(items) + '.')
    lines += ['', f"Anonymous score set SHA-256 `{result['anonymous_sha256']}`.", '']
    return '\n'.join(lines)


def unblind(anonymous_scores, mapping):
    """Reveal after scoring. Keep every anonymous trial and input digest."""
    _check(set(mapping) == set(ARMS) and set(mapping.values()) == set(anonymous_scores),
           'Mapping must assign each of U, C, H and F to a different scored ID')
    track = _verify_panels(anonymous_scores)
    _check(all(s['blind_id'] == name and s['file_sha256']['trajectories.npz'] == s['trace_sha256']
               for name,s in anonymous_scores.items()) and
           len({s['initial_states_sha256'] for s in anonymous_scores.values()}) == 1,
           'Invalid score provenance')
    arms = {k: _panel(anonymous_scores[mapping[k]]) for k in ARMS}
    paired = {a+'-'+b: _pair(arms[a], arms[b]) for a,b in CONTRASTS}
    result = dict(track=track, mapping=dict(mapping), anonymous_sha256=_sha(_wire(anonymous_scores)),
                  arms=arms, paired=paired)
    return result, _report(result)
