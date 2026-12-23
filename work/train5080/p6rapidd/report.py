"""Verify two matched endpoints and report C (archived) and D (new) locally."""
import csv
import json
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parents[3] / 'outputs/Train5080/Phase6-Rapid-D'
ARCHIVE = OUT.parent / 'Phase6-Rapid-C'
ORDERS = ('slow first','fast first')
CUES = {'slow': (1.10, 10), 'neutral': (1.30, 15), 'fast': (1.50, 10)}
HASHES = ('initial', 'initial_norm', 'initial_adam_hash', 'common_rollout', 'first_rollout')


def load(path):
    return json.loads(path.read_bytes())


def average(rows, key):
    return mean(r[key] for r in rows) if rows else None


def num(value):
    return f'{value:.4f}' if value is not None else 'n/a'


def trial(label, row, windows):
    result = dict(policy=label, start=row['start'], initial_hash=row['initial_hash'],
                  order='slow first' if row['order'] == 0 else 'fast first',
                  seconds=row['seconds'], terminated=row['terminated'], full=row['full'],
                  valid_walk=row['gait'], rapid_short_steps=row['symptom'] if row['gait'] else None,
                  joint_pass=row['joint'], mae_m_s=row['mae_m_s'], gap_m_s=row['response_m_s'])
    errors = []
    for cue, (target, count) in CUES.items():
        data = windows[str(row['start'])][cue] if row['full'] else []
        assert len(data) == (count if row['full'] else 0)
        absolute = [abs(v-target) for v in data]
        errors.extend(absolute)
        result[cue+'_m_s'] = mean(data) if data else None
        result[cue+'_mae_m_s'] = mean(absolute) if absolute else None
        if cue == 'slow':
            result['slow_first_s_m_s'] = mean(data[:5]) if data else None
            result['slow_second_s_m_s'] = mean(data[5:]) if data else None
            result['slow_first_s_mae_m_s'] = mean(absolute[:5]) if data else None
    if row['full']:
        assert abs(mean(errors)-row['mae_m_s']) < 1e-8
        assert abs(result['fast_m_s']-result['slow_m_s']-row['response_m_s']) < 1e-8
    issues = []
    if not row['full']:
        assert not row['gait']
        issues.append('Fall' if row['terminated'] else 'Early end')
    elif not row['gait']:
        issues.append('Gait')
    else:
        if row['symptom'] is not False:
            issues.append('Rapid short steps' if row['symptom'] else 'Unscored')
        if row['mae_m_s'] > .15:
            issues.append('High MAE')
        if row['response_m_s'] < .15:
            issues.append('Low gap')
    assert row['joint'] == (not issues)
    result.update(outcome=' + '.join(issues) or 'Pass',
                  secondary_flight=row.get('excess_flight') if row['gait'] else None,
                  secondary_toe=row.get('persistent_toe') if row['gait'] else None)
    return result


def panel(folder, policy, name):
    score, check, windows = [load(folder/(s+'.json')) for s in ('score','verified','windows')]
    assert sha256((folder/'score.json').read_bytes()).hexdigest() == check['score_hash']
    assert score['trace_sha256'] == check['trace_sha256']
    assert score['commands'] and score['track'] == 'Rapid'
    assert score['starts'] == check['starts'] == [r['start'] for r in score['rows']]
    assert check['initial_hashes'] == [r['initial_hash'] for r in score['rows']]
    assert len(set(check['starts'])) == len(set(check['initial_hashes'])) == len(score['rows']) == 20
    assert all(r['order'] == i % 2 for i,r in enumerate(score['rows']))
    rows = [dict(panel=name, **trial(policy,r,windows)) for r in score['rows']]
    valid = [r for r in rows if r['valid_walk']]
    faults = sum(r['rapid_short_steps'] is True for r in valid)
    missing = sum(r['rapid_short_steps'] is None for r in valid)
    joint = passes(rows)
    assert len(valid) == check['walking'] and sum(r['terminated'] for r in rows) == check['falls']
    assert faults == check['symptom_n'] and missing == check['unscored'] and joint == check['joint']
    assert check['passed'] == (joint >= 16 and not missing and 10*faults <= len(valid))
    return rows, valid, check


def endpoint(folder, slope=1.50):
    cfg, state = [load(folder/(s+'.json')) for s in ('config','state')]
    assert state['status'] == 'done' and state['matched_start'] and state['checkpoint_verified']
    assert cfg['steps'] == state['steps'] == 2_000_000 and state['iterations'] == 313
    assert cfg['parent_steps'] == 10_000_000 and cfg['seed'] == state['seed'] == 710002
    assert cfg['group'] == state['group'] == folder.name and cfg['track'] == 'Rapid'
    adjust = cfg['adjustment']
    assert adjust['discount_slope'] == slope and adjust['discount_cap'] == .5
    assert adjust['eval_command_gain'] == 1.25 and state['discount_hits'] > 0
    assert cfg['variant'] == adjust['variant'] == folder.name[-1]
    if folder.name == 'Rapid-D':
        for key,val in dict(brake_weight=0.6, brake_steps=125, brake_band=0.40).items():
            assert adjust.pop(key) == val, key
        assert 0 < state['brake_hits'] <= state['brake_steps'] <= state['slow_steps']
        assert state['brake_sum'] > 0
    for key in ('run', 'stage', 'start', 'group', 'variant', 'manifest', 'plan'):
        cfg.pop(key, None)
    adjust.pop('variant')
    rows, valid, check = panel(folder, folder.name, 'Original')
    return rows, valid, check, state, cfg


def passes(rows):
    return sum(r['joint_pass'] for r in rows)


def flags(valid, field):
    recorded = [r[field] for r in valid if r[field] is not None]
    return f'{sum(recorded)}/{len(recorded)}' if recorded else 'n/a'


def reasons(rows):
    failed = Counter(r['outcome'] for r in rows if not r['joint_pass'])
    return ', '.join(f'{v} {k}' for k,v in failed.items()) or 'none'


def by_order(rows, order):
    return [r for r in rows if r['order'] == order]


def matched(c,d):
    def index(rows):
        items = {(r['start'],r['order']): r for r in rows}
        assert len(items) == len(rows)
        return items
    x,y = index(c), index(d)
    assert x.keys() == y.keys()
    pairs = [(x[k],y[k]) for k in sorted(x)]
    assert all(a['initial_hash']==b['initial_hash'] and a['panel']==b['panel'] for a,b in pairs)
    return pairs


def paired_table(c,d):
    lines = ['| Order | C passes | D passes | Both walked | Slow 1st s | Slow 2nd s | Slow mean | Fast mean | Gap | MAE |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for order in ORDERS:
        xs,ys = [by_order(rows,order) for rows in (c,d)]
        valid = [(x,y) for x,y in matched(xs,ys) if x['valid_walk'] and y['valid_walk']]
        def metric(key):
            delta = mean(y[key]-x[key] for x,y in valid) if valid else None
            return f'{delta:+.4f}' if delta is not None else 'n/a'
        values = ' | '.join(metric(k+'_m_s') for k in ('slow_first_s','slow_second_s','slow','fast','gap','mae'))
        lines.append(f'| {order.capitalize()} | {passes(xs)}/{len(xs)} | {passes(ys)}/{len(ys)} | {len(valid)} | {values} |')
    return lines


def speed_table(groups):
    lines = ['| Group | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label, rows in groups:
        valid = [t for t in rows if t['valid_walk']]
        speed = ' | '.join(num(average(valid,k+'_m_s')) for k in
                           ['slow','fast','gap','mae','slow_first_s','slow_second_s'])
        lines.append(f"| {label} | {passes(rows)}/{len(rows)} | {len(valid)}/{len(rows)} | {flags(valid,'rapid_short_steps')} | {speed} | {flags(valid,'secondary_flight')} | {flags(valid,'secondary_toe')} |")
    return lines


def save(folder, rows, lines):
    with (folder/'Trials.csv').open('w', newline='', encoding='utf-8') as fp:
        writer = csv.DictWriter(fp,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    text = '\n'.join(lines)+'\n'
    (folder/'Results.md').write_text(text,encoding='utf-8')
    print(text)


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    info = load(OUT/'results.json')
    assert info['status'] == 'done' and info['pairing_verified']
    elapsed = int((datetime.fromisoformat(info['ended']) - datetime.fromisoformat(info['start'])).total_seconds())
    c, _, cc, cs, ccfg = endpoint(ARCHIVE/'Rapid-C')
    d, _, dc, ds, dcfg = endpoint(OUT/'Rapid-D')
    assert ccfg == dcfg and all(cs[k] == ds[k] == info['matched_hashes'][k] for k in HASHES)
    assert all(cc[k] == dc[k] for k in ('initial_hashes','starts'))
    assert all(info['jobs']['Rapid-D'][k] == dc[k] for k in ('joint','passed','trace_sha256'))
    pairs = matched(c,d)
    gains = sum(y['joint_pass'] and not x['joint_pass'] for x,y in pairs)
    losses = sum(x['joint_pass'] and not y['joint_pass'] for x,y in pairs)
    lines = [
        '# Phase 6 · Rapid short steps · C and D', '',
        f"**D {'passed' if dc['passed'] else 'did not pass'} the original panel with {dc['joint']}/20 successes.** C scored {cc['joint']}/20. On matching starts, D gained {gains} passes and lost {losses}.",
        '',
        f"D took {elapsed//60} min {elapsed%60} s including original scoring and verification. Both fits started from the same Rapid-V2 checkpoint at 10M steps and added 2M steps. Both used a slow overspeed discount slope of 1.50 and a 50% cap.",
        '',
        f"D added a training reward for approaching the slow target in the first second after a fast command. Weight was 0.60 and the speed band was 0.40 m/s. Of {ds['brake_steps']:,} eligible steps, {ds['brake_hits']:,} received positive credit, totaling {ds['brake_sum']:,.2f} reward units.",
        '', '## Primary comparison', '',
        *speed_table([('C',c),('D',d)]),
        '',
        'Speeds and errors use valid walks and m/s. Targets were 1.10, 1.30 and 1.50 m/s. Each pass requires a valid walk with no rapid short steps, MAE ≤ 0.15 and fast minus slow speed ≥ 0.15. The panel requires 16 passes, full scoring of valid walks and at most 10% Rapid flags among them. Flight and toe flags are descriptive.',
        '',
        *[f"- {label} missed trials · {reasons(rows)}. Falls {check['falls']}. Unscored walks {check['unscored']}." for label,rows,check in [('C',c,cc),('D',d,dc)]],
        '', '## Change by command order', '',
        'Pass counts include every start. Speed and error changes use D minus C on starts where both walked. The first two speed columns split the slow segment by second.', '',
        *paired_table(c,d), '',
        'Starting weights, normalization, optimizer state, first rollouts, reset IDs, initial-state hashes and command orders matched. Both used training seed 710002 and inference gain 1.25. These reused development starts assess one pair of policies.',
        '',
        '[Trial records](Trials.csv) · [Protocol](Protocol.md) · [Verification](results.json)',
    ]
    save(OUT, c+d, lines)


if __name__ == '__main__':
    main()
