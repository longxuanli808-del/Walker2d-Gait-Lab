"""Verify two matched endpoints and report B (archived) and C (new) locally."""
import csv
import json
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parents[3] / 'outputs/Train5080/Phase6-Rapid-C'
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


def endpoint(folder, slope):
    cfg, state, score, check, windows = [
        load(folder/(s+'.json')) for s in ('config','state','score','verified','windows')]
    assert state['status'] == 'done' and state['matched_start'] and state['checkpoint_verified']
    assert cfg['steps'] == state['steps'] == 2_000_000 and state['iterations'] == 313
    assert cfg['parent_steps'] == 10_000_000 and cfg['seed'] == state['seed'] == 710002
    assert cfg['group'] == state['group'] == folder.name and cfg['track'] == score['track'] == 'Rapid'
    assert cfg['adjustment']['discount_slope'] == slope and cfg['adjustment']['discount_cap'] == .5
    assert cfg['adjustment']['eval_command_gain'] == 1.25 and state['discount_hits'] > 0
    assert sha256((folder/'score.json').read_bytes()).hexdigest() == check['score_hash']
    assert score['trace_sha256'] == check['trace_sha256']
    assert score['starts'] == check['starts'] == [r['start'] for r in score['rows']]
    assert check['initial_hashes'] == [r['initial_hash'] for r in score['rows']]
    assert len(set(check['starts'])) == len(set(check['initial_hashes'])) == len(score['rows']) == 20
    assert all(r['order'] == i % 2 for i,r in enumerate(score['rows']))
    rows = [trial(folder.name,r,windows) for r in score['rows']]
    valid = [r for r in rows if r['valid_walk']]
    faults = sum(r['rapid_short_steps'] is True for r in valid)
    missing = sum(r['rapid_short_steps'] is None for r in valid)
    joint = sum(r['joint_pass'] for r in rows)
    assert len(valid) == check['walking'] and sum(r['terminated'] for r in rows) == check['falls']
    assert faults == check['symptom_n'] and missing == check['unscored'] and joint == check['joint']
    assert check['passed'] == (joint >= 16 and not missing and 10*faults <= len(valid))
    for key in ('run', 'stage', 'start', 'group', 'variant', 'manifest', 'plan'):
        cfg.pop(key, None)
    for key in ('variant', 'discount_slope'):
        cfg['adjustment'].pop(key, None)
    return rows, valid, check, state, cfg


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    info = load(OUT/'results.json')
    assert info['status'] == 'done'
    elapsed = int((datetime.fromisoformat(info['ended']) - datetime.fromisoformat(info['start'])).total_seconds())
    b, bv, bc, bs, bcfg = endpoint(OUT.parent/'Phase6-Rapid-AB/Rapid-B', 1.25)
    c, cv, cc, cs, ccfg = endpoint(OUT/'Rapid-C', 1.50)
    assert bcfg == ccfg and all(bs[k] == cs[k] for k in HASHES)
    assert all(bc[k] == cc[k] for k in ('initial_hashes','starts'))
    assert all(info['jobs']['Rapid-C'][k] == cc[k] for k in ('joint','passed','trace_sha256'))
    paired = list(zip(b,c))
    same = [(x,y) for x,y in paired if x['valid_walk'] and y['valid_walk']]
    gains = sum(y['joint_pass'] and not x['joint_pass'] for x,y in paired)
    losses = sum(x['joint_pass'] and not y['joint_pass'] for x,y in paired)
    lines = [
        '# Phase 6 · Rapid short steps · B and C',
        '',
        f"**C {'passed' if cc['passed'] else 'did not pass'} with {cc['joint']}/20 joint successes.** Archived B scored {bc['joint']}/20. C gained {gains} passes and lost {losses} on the same 20 starts.",
        '',
        f"C took {elapsed//60} min {elapsed%60} s including scoring and verification. Both fits started from Rapid-V2 at 10M steps and added 2M steps each. C increased the slow overspeed discount slope from 1.25 to 1.50. Both capped the discount at 50%.",
        '',
        '## Results',
        '',
        '| Policy | Valid walks /20 | Falls | Rapid flags | Unscored walks | Slow | Neutral | Fast | Gap | MAE | Joint /20 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    notes = []
    for label, rows, valid, check, state in [('B',b,bv,bc,bs), ('C',c,cv,cc,cs)]:
        metrics = ' | '.join(num(average(valid,k+'_m_s')) for k in ('slow','neutral','fast','gap','mae'))
        lines.append(f"| {label} | {len(valid)} | {check['falls']} | {check['symptom_n']} | {check['unscored']} | {metrics} | {check['joint']} |")
        failures = Counter(r['outcome'] for r in rows if not r['joint_pass'])
        misses = ', '.join(f'{reason} ({n})' for reason,n in failures.items()) or 'none'
        notes.append(f'- {label} missed trials · {misses}.')
        flags = []
        for key in ('flight','toe'):
            recorded = [r['secondary_'+key] for r in valid if r['secondary_'+key] is not None]
            flags.append(f'{sum(recorded)}/{len(recorded)} {key}' if recorded else f'{key} unavailable')
        notes.append(f"- {label} secondary flags · {', '.join(flags)}. The training discount removed {state['discount_sum']/state['placement_sum']:.1%} of slow-cue placement credit.")
    lines.extend([
        '',
        'Speeds and errors are in m/s, averaged over valid walks. Targets were 1.10, 1.30 and 1.50 m/s. A pass requires a valid walk with no rapid short steps, MAE ≤ 0.15 and fast minus slow speed ≥ 0.15 on that trial. The policy needs at least 16 passes, full Rapid scoring on valid walks and at most 10% Rapid flags among them. Flight and toe flags are descriptive only.',
        '', *notes, '',
        f'## Matched speed measurements · {len(same)} starts where both walked', '',
        '| Metric (m/s) | B | C | C minus B |', '|---|---:|---:|---:|',
    ])
    for key,label in [('slow','Slow speed'), ('neutral','Neutral speed'), ('fast','Fast speed'),
                      ('gap','Speed gap'), ('mae','Overall MAE'), ('slow_mae','Slow MAE'),
                      ('neutral_mae','Neutral MAE'), ('fast_mae','Fast MAE')]:
        vals = [average([pair[i] for pair in same],key+'_m_s') for i in (0,1)]
        delta = vals[1]-vals[0] if same else None
        lines.append(f'| {label} | {num(vals[0])} | {num(vals[1])} | {num(delta)} |')
    lines.extend(['','## Passes by command order','',
                  '| Command order after the neutral block | B | C | B only | C only | Both | Neither |',
                  '|---|---:|---:|---:|---:|---:|---:|'])
    for order in ('slow first','fast first'):
        matches = [(x['joint_pass'],y['joint_pass']) for x,y in paired if x['order']==order]
        assert len(matches)==10
        counts = Counter(matches)
        lines.append(f"| {order.capitalize()} | {sum(x for x,y in matches)}/10 | {sum(y for x,y in matches)}/10 | "
                     f"{counts[True,False]} | {counts[False,True]} | {counts[True,True]} | {counts[False,False]} |")
    lines.extend([
        '',
        'Starting policy weights, normalization, Adam state, first rollouts, evaluation starts, initial-state hashes and command orders matched. Both used training seed 710002 and inference gain 1.25. These reused development starts assess a single pair of policies. They do not measure variability across training seeds.',
        '',
        '[Trial records](Trials.csv) · [Protocol](Protocol.md) · [Verification](results.json)',
    ])
    with (OUT/'Trials.csv').open('w',newline='',encoding='utf-8') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(b[0]))
        writer.writeheader()
        writer.writerows(b+c)
    text='\n'.join(lines)+'\n'
    (OUT/'Results.md').write_text(text,encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
