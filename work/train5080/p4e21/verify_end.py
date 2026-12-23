"""Audit the 4E.21 development endpoints against the pinned 4E.20 controls.

This tool works entirely from the two archived runs. It verifies saved telemetry
summaries and optimizer records. A separate trace replay checks the NPZ arrays.
"""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import mean
from zipfile import ZipFile
import csv
import json
import math
import sys

here = Path(__file__).resolve().parent
src = here / 'src'
out = here.parents[2] / 'outputs/Train5080/Phase4E21'
sys.path.insert(0, str(src))
from compare19 import compare, score_panel

SEEDS = (840001, 842001)
STARTS = list(range(1840000, 1840020))
STEPS = list(range(2_000_000, 8_000_001, 2_000_000))
GAIT = ('full eligible pace upright balanced alternating low_slip drag_ok '
        'period_ok lead_ok symmetry_ok clearance_ok').split()
TRIAL_FIELDS = ('start initial_hash seconds full gait post_speed persistent_toe heel_cm '
                'stances_r stances_l missed_lower_r missed_lower_l no_lower_r no_lower_l '
                'no_lower no_lower_1cm no_lower_3cm pitch_deg step_hz placement_m '
                'fast_short unloaded hard_landing step_asym forward_share_r forward_share_l '
                'strikes_r strikes_l period_cv tilt_deg minor').split()


def table(filename):
    with (out / filename).open(newline='') as handle:
        return list(csv.DictReader(handle))


def write(filename, records):
    with (out / filename).open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(archive, key):
    return json.loads(archive.read(key + '.json'))


def check_sources(archive, version):
    queue = load(archive, 'results')
    assert queue == load(archive, 'queue') and queue['status'] == 'done'
    folder = here.parent / version / 'src'
    manifest = folder / 'manifest.json'
    assert digest(manifest) == queue['manifest']
    for name, expected in json.loads(manifest.read_bytes())['files'].items():
        assert digest(folder / name) == expected, name
    return queue


def check_trial(row, episode):
    """Rebuild the walk and event labels independently from the saved components."""
    context = row['start']
    assert all(row[k] == v for k, v in episode.items()), context
    assert row['full'] == (row['truncated'] and not row['terminated'])
    assert row['seconds'] == row['steps'] * .008
    if row['full']:
        assert row['steps'] == 1000
        assert row['eligible'] == (row['post_speed'] >= .5 and row['mean_bw'] >= .5)
        assert row['pace'] == (1 <= row['post_speed'] <= 1.6)
        assert row['upright'] == (row['tilt_deg'] <= 10)
        assert row['balanced'] == ((row['minor'] or 0) >= .30)
        assert row['alternating'] == (row['switch_hz'] >= 1)
        assert row['low_slip'] == (row['slip_fraction'] <= .1)
        assert row['drag_ok'] == (max(row['drag_r_s'], row['drag_l_s']) < .12)
        assert row['period_ok'] == (row['period_cv'] is not None and
                                    row['period_cv'] <= .3 and row['step_span_s'] >= 5)
        assert row['lead_ok'] == (min(row['right_ahead'], row['left_ahead']) >= .25
                                   and row['lead_changes'] >= 7)
        forward = (min(row['strikes_r'], row['strikes_l']) >= 3 and
                   min(row['forward_share_r'], row['forward_share_l']) >= .75)
        assert row['forward_ok'] == forward
        assert row['symmetry_ok'] == (forward and row['step_asym'] is not None
                                      and row['step_asym'] <= .25)
    valid = all(row[k] for k in GAIT)
    assert row['basic_gait'] == row['gait'] == row['strict_walk'] == valid, context
    event = None
    if valid:
        assert math.isfinite(row['post_speed']) and 0 <= row['unloaded'] <= 1
        assert row['fast_short'] == (row['step_hz'] > 5 and row['placement_m'] < .30)
        assert row['hard_landing'] == (row['landing_bw'] > 4)
        if row.get('no_lower') is not None:
            for side in 'rl':
                stances = row['stances_' + side]
                missed = row['missed_lower_' + side]
                assert stances >= 3 and 0 <= missed <= stances
                assert row['no_lower_' + side] == missed / stances
            ratio = max(row['no_lower_r'], row['no_lower_l'])
            assert row['no_lower_3cm'] <= ratio == row['no_lower'] <= row['no_lower_1cm']
            event = ratio >= .8
    assert row['symptom'] is event and row.get('persistent_toe') is event, context


def check_panel(panel, meta, cp, entry, seed, arm):
    assert panel['seed'] == meta['train_seed'] == seed
    assert panel['stage'] == meta['stage'] == arm
    assert cp == panel['checkpoint'] == meta['checkpoint']
    assert cp['steps'] == panel['steps'] == meta['steps']
    assert meta['starts'] == STARTS and panel['trace_sha256'] == meta['sha256']
    assert panel['total'] == len(meta['episodes']) == len(panel['rows']) == 20
    assert [r['start'] for r in panel['rows']] == STARTS
    for row, episode in zip(panel['rows'], meta['episodes']):
        check_trial(row, episode)
    good = [r for r in panel['rows'] if r['gait']]
    missing = sum(r['symptom'] is None for r in good)
    affected = sum(r['symptom'] is True for r in good)
    assert panel['full'] == sum(r['full'] for r in panel['rows'])
    assert panel['unscored'] == missing and panel['symptom_n'] == affected
    assert panel['rate'] == (affected / len(good) if good and not missing else None)
    assert panel['walking'] == panel['strict_walks'] == len(good)
    assert panel['eligible'] == (len(good) >= 16 and not missing and 10*affected >= 3*len(good))
    for key in ('fast_short', 'hard_landing'):
        assert panel[key + '_n'] == sum(r[key] is True for r in good)
    for stat, field in [('speed', 'post_speed'), ('unloaded', 'unloaded')]:
        assert panel[stat] == (mean(r[field] for r in good) if good else None)
    assert all(panel[key] == val for key, val in entry.items())
    return score_panel('Toe', panel, STARTS, fresh=True)


def check_fit(archive, seed, arm, fits):
    version = 'p4e20' if arm == 'T0' else 'p4e21'
    prefix = f'{seed}/{arm}/'
    def get(key):
        return load(archive, prefix + key)
    cfg, state, checkpoints, timeline, summary = map(get, [
        'config', 'state', 'checkpoints', 'timeline', 'summary'])
    assert cfg['seed'] == state['seed'] == summary['seed'] == seed == cfg['reset_base'] == state['reset_base']
    assert cfg['run'] == state['run'] == version
    assert cfg['group'] == state['stage'] == summary['stage'] == arm
    assert state['status'] == 'done' and summary['reloaded']
    assert cfg['split'] == 'development' and cfg['eval_starts'] == cfg['development'] == STARTS
    assert cfg['ground_gate'] is False and cfg['task'] == 'Walker2d-v5'
    assert cfg['envs'] == 128 and cfg['workers'] == 4 and cfg['device'] == 'cpu'
    assert cfg['lr'] == .0003 and cfg['batch_size'] == 256 and cfg['epochs'] == 10
    assert cfg['rollout'] == 50 and cfg['last_of_each_2M'] == 25 and cfg['restart_at'] == STEPS[0]
    assert cfg['reward_arm'] == ('cadence1' if arm == 'T0' else 'heel1')
    for name, expected in cfg['files'].items():
        assert digest(here.parent / version / 'src/toe' / name) == expected, name
    assert cfg['reward_sha256'] == cfg['files'][cfg['reward_file']]
    assert state['checkpoints'] == checkpoints
    assert [cp['steps'] for cp in checkpoints] == cfg['save'] == [0, *STEPS]
    assert state['initial'] == checkpoints[0]['weights']
    assert state['restart_weights'] == checkpoints[1]['weights']
    assert len({cp['weights'] for cp in checkpoints}) == len(checkpoints)
    metrics = [json.loads(line) for line in archive.read(prefix + 'metrics.jsonl').splitlines()]
    assert len(metrics) == state['iterations'] == summary['iterations'] == 1252
    steps = updates = 0
    for i, row in enumerate(metrics, 1):
        samples = 128 * (25 if i % 313 == 0 else 50)
        batches = math.ceil(samples / 256) * 10
        steps += samples
        updates += batches
        assert row['steps'] == steps and row['iterations'] == i and row['epochs_entered'] == i * 10
        assert row['used_minibatches'] == row['planned_minibatches'] == batches
        assert row['adam_steps'] == updates and not row['short_update']
    assert steps == cfg['steps'] == state['steps'] == summary['steps'] == STEPS[-1]
    assert updates == state['adam_steps'] == summary['adam_steps'] == 312520
    panels = {}
    assert len(timeline) == 4
    for cp, entry in zip(checkpoints[1:], timeline):
        step = cp['steps']
        sub = '' if step == STEPS[-1] else f'dev-{step}/'
        panels[step] = check_panel(get(sub+'score'), get(sub+'trajectories'), cp, entry, seed, arm)
    final = panels[STEPS[-1]]
    assert final['timeline'] == timeline and final['trace_sha256'] == summary['trace_sha256']
    assert all(final[key] == state[key] for key in ('walking', 'strict_walks', 'symptom_n', 'unloaded'))
    fits.append(dict(seed=seed, arm=arm, phase=version, steps=steps, iterations=len(metrics),
                     adam_updates=updates, elapsed_s=state['elapsed'], available_min_GiB=min(
                         row['availableGiB'] for row in metrics), initial_weights=state['initial'],
                     first_rollout=state['first_rollout'], model=checkpoints[-1]['model'],
                     normalization=checkpoints[-1]['norm'], trajectory=summary['trace_sha256'],
                     reward=cfg['reward_sha256']))
    return cfg, state, panels


def compare_pair(seed, step, control, repair, results):
    """Independently re-pair starts and check the exact endpoint decision."""
    endpoint = step == STEPS[-1]
    decision = compare('Toe', control, repair)
    matched = []
    for left, right in zip(control['rows'], repair['rows']):
        assert left['start'] == right['start'] and left['initial_hash'] == right['initial_hash']
        if left['gait'] and right['gait'] and abs(left['post_speed'] - right['post_speed']) <= .2:
            matched.append((left, right))
    n = len(matched)
    assert decision['matched'] == n
    assert decision['matched_starts'] == [a['start'] for a, _ in matched]
    for arm, panel in [('T0', control), ('T1', repair)]:
        failed = [r for r in panel['rows'] if r['full'] and not r['gait']]
        counts = {k: sum(not r[k] for r in failed) for k in GAIT[1:]}
        results['Gait-checks'].append(dict(seed=seed, steps=step, arm=arm,
            trials=len(panel['rows']), completed=panel['full'], basic_walks=panel['walking'],
            early=len(panel['rows']) - panel['full'], completed_invalid=len(failed),
            failed_checks=' | '.join(f'{key}={num}' for key, num in counts.items() if num)))
        for row in panel['rows']:
            results['Development-trials'].append(dict(
                seed=seed, steps=step, arm=arm, matched=row['start'] in decision['matched_starts'],
                **{k: row.get(k) for k in TRIAL_FIELDS}))
    for a, b in matched:
        record = dict(seed=seed, steps=step, start=a['start'], initial_hash=a['initial_hash'],
                      speed_gap=abs(a['post_speed']-b['post_speed']))
        for field in ('post_speed', 'persistent_toe', 'no_lower', 'heel_cm',
                      'fast_short', 'step_hz', 'placement_m', 'unloaded', 'hard_landing'):
            record[field+'_T0'], record[field+'_T1'] = a.get(field), b.get(field)
        results['Matched-pairs'].append(record)

    def events(side):
        values = [pair[side]['persistent_toe'] for pair in matched]
        return sum(values) if values and None not in values else None

    baseline = events(0)
    remaining = events(1)
    assert decision['hits'] == [baseline, remaining]
    if endpoint:
        tests = dict(reference_walk=control['walking'] >= 16, repair_walk=repair['walking'] >= 16,
                     enough_pairs=n >= 10, measurable=control['unscored'] == repair['unscored'] == 0,
                     baseline_present=10 * control['symptom_n'] >= 3 * control['walking'] > 0,
                     matched_baseline=baseline is not None and 10 * baseline >= 3 * n > 0,
                     residual=remaining is not None and 10 * remaining <= n)
        if not tests['reference_walk'] or not tests['repair_walk']:
            status = 'gait failed'
        elif not tests['enough_pairs']:
            status = 'no match'
        elif not tests['measurable']:
            status = 'unscored'
        elif not tests['baseline_present'] or not tests['matched_baseline']:
            status = 'no baseline'
        else:
            status = 'passed' if tests['residual'] else 'missed'
        assert tests == decision['tests'] and status == decision['status']
        assert decision['passed'] == all(tests.values())
        decision['result'] = (f"{repair['walking']}/20 walks | toe {decision['target_text']} | "
                              f"{decision['status']}")
    summary = dict(seed=seed, steps=step, completed_T0=control['full'], completed_T1=repair['full'],
                   valid_T0=control['walking'], valid_T1=repair['walking'],
                   toe_T0=control['symptom_n'], toe_T1=repair['symptom_n'],
                   missing_T0=control['unscored'], missing_T1=repair['unscored'],
                   matches=n, matched_toe_T0=baseline, matched_toe_T1=remaining,
                   residual_fraction=remaining/n if remaining is not None else None,
                   decision=decision['status'] if endpoint else 'descriptive',
                   failed_tests=' | '.join(k for k, ok in decision['tests'].items()
                                           if endpoint and not ok))
    for field in ('post_speed', 'heel_cm', 'no_lower', 'fast_short', 'step_hz',
                  'placement_m', 'unloaded', 'hard_landing'):
        for index, arm in enumerate(('T0', 'T1')):
            values = [pair[index].get(field) for pair in matched]
            fn = sum if field in ('fast_short', 'hard_landing') else mean
            val = fn(values) if values and None not in values else None
            assert decision['measures'][field][index] == val
            summary[field+'_'+arm] = val
    results['Toe-screen'].append(summary)
    return decision if endpoint else None


def audit(previous, current):
    results = {name: [] for name in ('Training-checks', 'Gait-checks', 'Development-trials',
                                     'Matched-pairs', 'Toe-screen')}
    check_sources(previous, 'p4e20')
    q = check_sources(current, 'p4e21')
    assert q['parallelism'] == 2
    assert q['actual_steps'] == q['planned_steps'] == 16_000_000
    assert set(q['jobs']) == set(q['cases']) == {f'{seed}-T1' for seed in SEEDS}
    replays = load(current, 'checks')
    assert len(replays) == 16
    replay_map = {(int(r['seed']), r['arm'], r['steps']): r for r in replays}
    assert len(replay_map) == 16
    pins = json.loads((src / 'references.json').read_bytes())
    assert set(pins) == {str(seed) for seed in SEEDS}
    assert digest(src/'compare19.py') == digest(here.parent/'p4e20/src/compare19.py')
    assert digest(src/'toe/toe_reward.py') == digest(here.parent/'p4e19/src/toe/toe_reward.py')
    for seed in SEEDS:
        job_id = f'{seed}-T1'
        for name, expected in pins[str(seed)].items():
            assert sha256(previous.read(f'{seed}/T0/{name}')).hexdigest() == expected
        job = q['jobs'][job_id]
        assert job['status'] == 'done' and job['seed'] == seed and job['stage'] == 'T1'
        assert job['total'] == STEPS[-1]
        base, start, controls = check_fit(previous, seed, 'T0', results['Training-checks'])
        cfg, state, repairs = check_fit(current, seed, 'T1', results['Training-checks'])
        for key in base.keys() - {'run','group','start','reward_arm','reward_file','reward_sha256','files'}:
            assert cfg[key] == base[key], (seed, key)
        for key in base['files'].keys() - {'job.py', 'vec.py'}:
            assert cfg['files'][key] == base['files'][key], (seed, key)
        assert cfg['baseline_hash'] == base['reward_sha256']
        assert cfg['control'] == f'p4e20/{seed}/T0'
        assert cfg['control_initial'] == start['initial'] == state['initial'] == job['initial']
        assert cfg['control_first_rollout'] == start['first_rollout'] == state['first_rollout']
        assert state['control_rollout_matched'] and state['reset_base'] == start['reset_base']
        assert job['walking'] == state['walking'] and job['hits'] == state['symptom_n']
        assert controls[STEPS[-1]]['walking'] == controls[STEPS[-1]]['symptom_n'] == 20
        for step in STEPS:
            for arm, panel in [('T0', controls[step]), ('T1', repairs[step])]:
                replay = replay_map[seed, arm, step]
                assert replay['digest'] == panel['trace_sha256']
                assert replay['walks'] == panel['walking'] and replay['toe'] == panel['symptom_n']
                assert replay['trials'] == 20 and replay['preview_start'] not in STARTS
            decision = compare_pair(seed, step, controls[step], repairs[step], results)
            if step == STEPS[-1]:
                assert decision == q['cases'][job_id] == load(current, f'{seed}/decision')
                assert job['result'] == decision['result']
                print(job_id, decision['result'])
    assert len({r['initial_weights'] for r in results['Training-checks']}) == 2
    assert len(results['Development-trials']) == 320
    assert len(results['Matched-pairs']) == sum(r['matches'] for r in results['Toe-screen'])
    return q, results


def main():
    if not __debug__:
        raise RuntimeError('Run without optimization so checks are enabled.')
    with ZipFile(here.parent/'p4e20/end.zip') as previous, ZipFile(here/'end.zip') as current:
        queue, results = audit(previous, current)
        out.mkdir(parents=True, exist_ok=True)
        for name, records in results.items():
            if records:
                write(name + '.csv', records)
            else:
                assert name == 'Matched-pairs'
                (out/'Matched-pairs.csv').write_text('seed,steps,start,initial_hash,speed_gap\n')
        (out/'Queue.json').write_bytes(current.read('results.json'))
    elapsed = datetime.fromisoformat(queue['ended']) - datetime.fromisoformat(queue['start'])
    print('Verified', elapsed, 'minimum available GiB', round(queue['min_free_ram_gib'], 2))


if __name__ == '__main__':
    main()
