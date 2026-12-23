"""Verify the locked 4E.22 validation run using only the archived scalar records.

Rebuild trial labels, matching and decisions independently, then cross-check the
frozen scorer and the scheduler. Raw contacts, the distribution of swing heights
and model files are checked separately on the training host.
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
out = here.parents[2] / 'outputs/Train5080/Phase4E22'
sys.path.insert(0, str(src))
from compare19 import compare, outcome, score_panel

BLOCK = 2_000_000
SOURCE_WEIGHTS = 'bc04b1b7ec01b2409505b209297e00e2d5fc052c67a72117c9ca9cfdf5067541'
SEEDS = {'Rapid': [910101, 911101, 912101], 'Toe': [920101, 921101, 922101],
         'Flight': [930101, 931101, 932101]}
ARMS = {'Rapid': ('R0', 'R3'), 'Toe': ('T0', 'T1'), 'Flight': ('F0', 'F1')}
REWARDS = dict(R0='cadence0', R3='cadence3', T0='cadence1', T1='heel1',
               F0='cadence1', F1='flight1')
STARTS = {name: list(range(n, n+20)) for name, n in zip(SEEDS, (2910000, 2920000, 2930000))}
CHECKS = ('pace upright ground balanced alternating low_slip drag_ok period_ok '
          'lead_ok symmetry_ok clearance_ok gait').split()
BASIC = ['full', 'eligible'] + [k for k in CHECKS if k not in ('ground', 'gait')]
MEANS = ('post_speed', 'unloaded', 'step_hz', 'placement_m', 'heel_cm', 'no_lower')
EVENTS = ('fast_short', 'persistent_toe', 'hard_landing')
PAIR_FIELDS = ('symptom', *MEANS, *EVENTS, 'excess_flight', 'landing_bw')
TRIAL_FIELDS = ('start initial_hash seconds terminated truncated basic_gait gait strict_walk '
                'symptom post_speed step_hz placement_m fast_short unloaded excess_flight '
                'persistent_toe heel_cm stances_r stances_l missed_lower_r missed_lower_l '
                'no_lower_r no_lower_l no_lower no_lower_1cm no_lower_3cm pitch_deg '
                'landing_bw hard_landing tilt_deg minor switch_hz slip_fraction drag_r_s '
                'drag_l_s period_cv step_span_s right_ahead left_ahead lead_changes '
                'forward_ok step_r step_l step_asym forward_share_r forward_share_l '
                'strikes_r strikes_l clear_r clear_l ground mean_bw reason').split() + BASIC
TABLES = ('Training-checks', 'Gait-checks', 'Validation-trials', 'Matched-pairs',
          'Comparisons', 'Rapid-source')


def load(archive, key):
    return json.loads(archive.read(key + '.json'))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_hash(value):
    assert len(value) == 64 and len(bytes.fromhex(value)) == 32


def expect(record, **values):
    for key, value in values.items():
        assert record[key] == value, (key, record[key], value)


def check_trial(track, row, episode):
    """Only the flight arm gates walking on unsupported time."""
    expect(row, **episode)
    check_hash(row['initial_hash'])
    assert all(math.isfinite(x) for x in row.values() if isinstance(x, float))
    assert 1 <= row['steps'] <= 1000 and (row['terminated'] or row['truncated'])
    assert row['seconds'] == row['steps']*.008 and row['speed'] == row['distance']/row['seconds']
    assert row['full'] == (row['truncated'] and not row['terminated'])
    if not row['full']:
        assert not any(row[k] for k in (*CHECKS, 'eligible', 'basic_gait', 'strict_walk'))
        assert all(row[k] is None for k in ('symptom', 'excess_flight', *EVENTS))
        return
    assert row['steps'] == 1000 and row['post_speed'] == row['post_distance']/7
    assert math.isclose(row['unloaded'] + row['single'] + row['both'], 1.)
    assert 0 <= row['unloaded'] <= 1 and row['switch_hz'] == row['switches']/7
    if row['minor'] is not None:
        assert row['minor'] == min(row['left_load'], row['right_load'])
        assert math.isclose(row['left_load'] + row['right_load'], 1.)
    reason = ('low progress' if row['post_speed'] < .5 else
              'insufficient foot load' if row['mean_bw'] < .5 else 'eligible')
    enough = min(row['strikes_r'], row['strikes_l']) >= 3
    forward = enough and min(row['forward_share_r'], row['forward_share_l']) >= .75
    sr, sl = row['step_r'], row['step_l']
    asym = None if None in (sr, sl) or min(sr, sl) <= 0 else 2*abs(sr-sl)/(sr+sl)
    if row['clearance_ok']:
        # The 75% swing-height check itself requires the raw telemetry.
        assert enough and min(row['clear_r'], row['clear_l']) >= .02
    landed = min(row['landings_r'], row['landings_l']) >= 3
    for key in ('period_cv', 'step_span_s', 'step_hz', 'placement_m', 'landing_bw'):
        assert (row[key] is not None) == landed
    if landed:
        rate = (row['landings_r'] + row['landings_l'] - 1)/row['step_span_s']
        assert math.isclose(row['step_hz'], rate, rel_tol=1e-12)
    expect(row, eligible=reason == 'eligible', reason=reason,
           pace=1 <= row['post_speed'] <= 1.6, upright=row['tilt_deg'] <= 10,
           balanced=(row['minor'] or 0) >= .30, alternating=row['switch_hz'] >= 1,
           low_slip=row['slip_fraction'] <= .1, drag_ok=max(row['drag_r_s'], row['drag_l_s']) < .12,
           period_ok=landed and row['period_cv'] <= .3 and row['step_span_s'] >= 5,
           lead_ok=min(row['right_ahead'], row['left_ahead']) >= .25 and row['lead_changes'] >= 7,
           placement_count_ok=enough, forward_ok=forward, step_asym=asym,
           symmetry_ok=forward and asym is not None and asym <= .25,
           stride_ok=row['lead_ok'] and row['symmetry_ok'] and row['clearance_ok'],
           ground=row['unloaded'] <= (.20 if track == 'Flight' else .10),
           excess_flight=row['unloaded'] > .10,
           fast_short=(row['step_hz'] > 5 and row['placement_m'] < .30) if landed else None,
           hard_landing=(row['landing_bw'] > 4) if landed else None)
    basic = all(row[k] for k in BASIC)
    valid = basic and (track != 'Flight' or row['unloaded'] <= .20)
    toe = None
    if row.get('no_lower') is not None:
        assert valid
        for side in 'rl':
            stances, missed = row['stances_'+side], row['missed_lower_'+side]
            assert stances >= 3 and 0 <= missed <= stances
            assert row['no_lower_'+side] == missed/stances
        ratio = max(row['no_lower_r'], row['no_lower_l'])
        assert 0 <= row['no_lower_3cm'] <= ratio == row['no_lower'] <= row['no_lower_1cm'] <= 1
        toe = ratio >= .8
    event = dict(Rapid=row['fast_short'], Toe=toe, Flight=row['excess_flight'])[track]
    expect(row, basic_gait=basic, gait=valid, persistent_toe=toe, symptom=event if valid else None,
           strict_walk=valid and (track != 'Flight' or row['unloaded'] <= .10))


def check_panel(track, panel, meta, checkpoint, seed, arm, results):
    starts = STARTS[track]
    expect(meta, starts=starts, train_seed=seed, stage=arm, steps=checkpoint['steps'], checkpoint=checkpoint)
    expect(panel, seed=seed, stage=arm, steps=checkpoint['steps'], checkpoint=checkpoint,
           total=20, trace_sha256=meta['sha256'])
    check_hash(meta['sha256'])
    rows = panel['rows']
    assert [r['start'] for r in rows] == starts and len(meta['episodes']) == 20
    for row, episode in zip(rows, meta['episodes']):
        check_trial(track, row, episode)
        results['Validation-trials'].append(dict(track=track, seed=seed, arm=arm, steps=panel['steps'],
                                                 **{k: row.get(k) for k in TRIAL_FIELDS}))
    good = [r for r in rows if r['gait']]
    n = len(good)
    missing = sum(r['symptom'] is None for r in good)
    hits = sum(r['symptom'] is True for r in good)
    eligible = n >= 16 and not missing and 10*hits >= 3*n
    expect(panel, full=sum(r['full'] for r in rows), walking=n, strict_walks=sum(r['strict_walk'] for r in rows),
           symptom_n=hits, rate=hits/n if n and not missing else None,
           checks={k: sum(r[k] for r in rows) for k in CHECKS})
    fields = dict(speed='post_speed', unloaded='unloaded')
    if track == 'Rapid':
        expect(panel, eligible_baseline=eligible, unscored=0)
        fields.update(step_hz='step_hz', placement_m='placement_m')
    if track == 'Toe':
        expect(panel, eligible=eligible, unscored=missing,
               fast_short_n=sum(r['fast_short'] is True for r in good),
               hard_landing_n=sum(r['hard_landing'] is True for r in good))
    for metric, key in fields.items():
        assert panel[metric] == (mean(r[key] for r in good) if good else None)
    invalid = [r for r in rows if r['full'] and not r['gait']]
    gates = BASIC[1:] + (['ground'] if track == 'Flight' else [])
    counts = {k: sum(not r[k] for r in invalid) for k in gates}
    results['Gait-checks'].append(dict(track=track, seed=seed, arm=arm, steps=panel['steps'],
        trials=20, completed=panel['full'], basic_walks=sum(r['basic_gait'] for r in rows), valid_walks=n,
        strict_walks=panel['strict_walks'], affected=hits, missing=missing, early=20-panel['full'],
        completed_invalid=len(invalid), failed_checks=' | '.join(f'{k}={v}' for k,v in counts.items() if v),
        failed_forward=sum(not r['forward_ok'] for r in invalid),
        failed_asymmetry=sum(r['forward_ok'] and not r['symmetry_ok'] for r in invalid)))
    return score_panel(track, panel, starts, fresh=True)


def check_training(archive, prefix, track, seed, arm, job, manifest, origin, results):
    def get(key):
        return load(archive, prefix + key)
    cfg, state, cp, summary, previews = map(get, ('config', 'state', 'checkpoints', 'summary', 'previews'))
    rapid = track == 'Rapid'
    steps = (2 if rapid else 4)*BLOCK
    planned = list(range(BLOCK if rapid else 0, steps+1, BLOCK))
    iterations = 313*(steps//BLOCK)
    updates = 78130*(steps//BLOCK)
    files = {k.split('/')[1]: v for k, v in manifest['files'].items()
             if k.startswith(track.lower()+'/') and k.endswith(('.py', '.json'))}
    expect(cfg, run='p4e22', seed=seed, group=arm, task='Walker2d-v5', eval_starts=STARTS[track],
           split='validation', cpu=True, device='cpu', workers=4, envs=128, steps=steps, reset_base=seed,
           rollout=50, last_of_each_2M=25, epochs=10, batch_size=256, lr=.000075 if rapid else .0003,
           policy='TwinPolicy', feature_stats='pooled', gamma=.99, gae_lambda=.95, target_kl=None,
           mlp=[64, 64], norm_rew=True, norm_obs=True, restart_at=[] if rapid else BLOCK,
           reward_arm=REWARDS[arm], files=files, lock=manifest['requirements'])
    expect(state, run='p4e22', seed=seed, stage=arm, status='done', steps=steps, reset_base=seed,
           total=steps, iterations=iterations, adam_steps=updates, checkpoints=cp)
    expect(summary, seed=seed, stage=arm, steps=steps, reloaded=True, iterations=iterations, adam_steps=updates)
    assert [x['steps'] for x in cp] == [x['steps'] for x in previews] == planned
    for item in cp:
        check_hash(item['model'])
        check_hash(item['norm'])
    check_hash(state['first_rollout'])
    if track != 'Toe':
        check_hash(state['common_rollout'])
        expect(summary, initial=state['initial'], first_rollout=state['first_rollout'],
               common_rollout=state['common_rollout'])
    if rapid:
        reward = ['gait_reward.py'] if arm == 'R0' else ['gait_reward.py', 'v3.py', 'placement.py']
        expect(cfg, ground_gate=False, source=origin['origin'], checkpoint=origin['checkpoint'],
               initial_offset=4*BLOCK, env_seed_start=seed, reward_files={k:files[k] for k in reward})
        expect(state, source=origin['checkpoint'], initial=SOURCE_WEIGHTS)
        expect(summary, cumulative_steps=6*BLOCK, updates=iterations*10)
    else:
        file = {'T1':'toe_reward.py', 'F1':'gait_reward.py'}.get(arm, 'base_reward.py')
        expect(cfg, save=planned, reward_file=file, reward_sha256=files[file])
        assert len({x['weights'] for x in cp}) == len(cp)
        for item in cp:
            check_hash(item['weights'])
        check_hash(state['restart_rollout'])
        expect(state, initial=cp[0]['weights'], restart_weights=cp[1]['weights'])
        if track == 'Toe':
            expect(cfg, ground_gate=False, baseline_hash=files['base_reward.py'])
            if arm == 'T1':
                expect(cfg, control=f'p4e22/{seed}/T0', control_initial=state['initial'],
                       control_first_rollout=state['first_rollout'])
                assert state['control_rollout_matched']
        else:
            expect(cfg, ramp_steps=BLOCK if arm == 'F1' else 0)
            expect(summary, reset_base=seed, restart_weights=cp[1]['weights'])

    metrics = [json.loads(line) for line in archive.read(prefix+'metrics.jsonl').splitlines()]
    assert len(metrics) == iterations
    samples = used = 0
    for i, row in enumerate(metrics, 1):
        assert all(math.isfinite(x) for x in row.values() if isinstance(x, float))
        rollout = 128*(25 if i % 313 == 0 else 50)
        batches = math.ceil(rollout/256)*10
        samples += rollout
        used += batches
        expect(row, iterations=i, steps=samples, epochs_entered=10*i, adam_steps=used, used_minibatches=batches)
        if not rapid:
            expect(row, planned_minibatches=batches, short_update=False)
        if track == 'Flight':
            expect(row, support_scale=min(1., samples/BLOCK) if arm == 'F1' else 0.,
                   last_step_support_scale=min(1., (samples-128)/BLOCK) if arm == 'F1' else 0.)
    expect(state, **metrics[-1])
    assert samples == steps and used == updates
    for snap in previews:
        if snap['steps']:
            expect(snap, **{k:metrics[snap['iterations']-1][k] for k in ('steps','iterations','reward','kl','loss')})
    panel = check_panel(track, get('score'), get('trajectories'), cp[-1], seed, arm, results)
    assert panel['trace_sha256'] == summary['trace_sha256']
    expect(state, **{k:panel[k] for k in ('walking', 'strict_walks', 'symptom_n', 'unloaded')})
    expect(job, status='done', seed=seed, stage=arm, total=steps, initial=state['initial'],
           walking=panel['walking'], strict=panel['strict_walks'], hits=None if panel['unscored'] else panel['symptom_n'],
           rollout=state['first_rollout' if track == 'Toe' else 'common_rollout'])
    if arm == 'T0':
        assert job['eligible'] == panel['eligible']
    results['Training-checks'].append(dict(track=track, seed=seed, arm=arm, steps=steps,
        cumulative_steps=summary.get('cumulative_steps', steps), iterations=iterations, adam_updates=updates,
        elapsed_s=state['elapsed'], available_min_GiB=min(r['availableGiB'] for r in metrics),
        lr=cfg['lr'], reward=REWARDS[arm], initial_weights=state['initial'], first_rollout=state['first_rollout'],
        common_rollout=state.get('common_rollout'), model=cp[-1]['model'], normalization=cp[-1]['norm'],
        trajectory=summary['trace_sha256']))
    return panel, cfg['versions']


def paired_metrics(track, seed, control, repair, records):
    """Rebuild the matched cohort from trial starts, independent of the archived decision."""
    pairs = []
    for a, b in zip(control['rows'], repair['rows']):
        assert (a['start'], a['initial_hash']) == (b['start'], b['initial_hash'])
        if not (a['gait'] and b['gait']):
            continue
        gap = abs(a['post_speed']-b['post_speed'])
        if gap > .20:
            continue
        pairs.append((a,b))
        if records is not None:
            item = dict(track=track, seed=seed, control=control['stage'], repair=repair['stage'],
                        start=a['start'], initial_hash=a['initial_hash'], speed_gap=gap)
            for key in PAIR_FIELDS:
                item[key+'_control'], item[key+'_repair'] = a.get(key), b.get(key)
            records.append(item)
    n = len(pairs)
    values = {}
    for field in ('symptom', *MEANS, *EVENTS):
        fn = mean if field in MEANS else sum
        values[field] = []
        for side in (0,1):
            xs = [pair[side].get(field) for pair in pairs]
            values[field].append(fn(xs) if n and None not in xs else None)
        if field in EVENTS:
            absent = [b[field] for a,b in pairs if a.get(field) is False and b.get(field) is not None]
            values[field+'_returns'] = [sum(absent), len(absent)]
    hits = values.pop('symptom')
    tests = dict(reference_walk=control['walking'] >= 16, repair_walk=repair['walking'] >= 16, enough_pairs=n >= 10)
    if track == 'Flight':
        u,v = values['unloaded']
        values.update(drop_pp=100*(u-v) if n else None, relative_drop=(u-v)/u if n and u else None)
        tests.update(strict_repair=repair['strict_walks'] >= 16,
                     absolute_drop=bool(n and u-v >= .05-1e-12), relative_drop=bool(n and u>0 and v<=u/2+1e-12))
    else:
        tests.update(measurable=control['unscored'] == repair['unscored'] == 0,
                     baseline_present=10*control['symptom_n'] >= 3*control['walking'] > 0,
                     matched_baseline=hits[0] is not None and 10*hits[0] >= 3*n > 0,
                     residual=hits[1] is not None and 10*hits[1] <= n)
        if track == 'Rapid':
            tests.update(cadence_drop=bool(n and values['step_hz'][0]-values['step_hz'][1] >= .5-1e-12),
                         lead_gain=bool(n and values['placement_m'][1]-values['placement_m'][0] >= .05-1e-12))
    if not tests['reference_walk'] or not tests['repair_walk']:
        status = 'gait failed'
    elif not tests['enough_pairs']:
        status = 'no match'
    elif track == 'Flight' and values['unloaded'][0] < .05-1e-12:
        status = 'low baseline'
    elif not tests.get('measurable', True):
        status = 'unscored'
    elif not tests.get('baseline_present', True) or not tests.get('matched_baseline', True):
        status = 'no baseline'
    else:
        status = 'passed' if all(tests.values()) else 'missed'
    decision = compare(track, control, repair)
    expect(decision, tests=tests, matched=n, matched_starts=[a['start'] for a,b in pairs],
           walks=[control['walking'], repair['walking']], strict=[control['strict_walks'], repair['strict_walks']],
           measures=values, hits=hits, status=status, passed=all(tests.values()),
           new_impacts=[a['start'] for a,b in pairs if not a['hard_landing'] and b['hard_landing']])
    return decision


def summarize(track, seed, a, b, decision):
    second = b or {}
    hits = decision.get('hits', [None, None])
    measures = decision.get('measures', {})
    tests = decision.get('tests', {})
    row = dict(track=track, seed=seed, control=a['stage'], repair=second.get('stage', ARMS[track][1]),
               skipped=b is None, control_walks=a['walking'], repair_walks=second.get('walking'),
               strict_control=a['strict_walks'], strict_repair=second.get('strict_walks'),
               control_hits=a['symptom_n'], repair_hits=second.get('symptom_n'),
               control_missing=a['unscored'], repair_missing=second.get('unscored'),
               matched=decision.get('matched'), matched_control_hits=hits[0], matched_repair_hits=hits[1],
               target=decision['target_text'], decision=decision['status'], passed=decision['passed'],
               failed_tests=' | '.join(k for k,v in tests.items() if not v) if b else 'T0 ineligible',
               source_repair_pass=tests.get('resolved_vs_source'),
               drop_pp=measures.get('drop_pp'), relative_drop=measures.get('relative_drop'))
    for key in (*MEANS, *EVENTS):
        row[key+'_control'], row[key+'_repair'] = measures.get(key, [None, None])
    return row


def assess(track, seed, a, b, source, results):
    if b is None:
        assert track == 'Toe' and not a['eligible']
        status = 'gait failed' if a['walking'] < 16 else 'unscored' if a['unscored'] else 'no baseline'
        result = dict(status=status, walking_status='fail' if a['walking'] < 16 else 'unavailable',
                      walks=[a['walking'], None], passed=False, target_text='T1 skipped', secondary_text='-',
                      screened={k:a[k] for k in ('walking','symptom_n','unscored','eligible')})
    else:
        result = paired_metrics(track, seed, a, b, results['Matched-pairs'])
        if track == 'Rapid':
            for arm, key in [(a,'source_to_control'), (b,'source_to_repair')]:
                sub = paired_metrics(track, seed, source, arm, None)
                result[key] = sub
                results['Rapid-source'].append(summarize(track, seed, source, arm, sub))
            resolved = result['source_to_repair']['passed']
            result['tests']['resolved_vs_source'] = resolved
            if result['passed'] and not resolved:
                result.update(status='missed', passed=False)
            assert result == outcome('Rapid', a, b, source=source)
    results['Comparisons'].append(summarize(track, seed, a, b, result))
    result.update(arms=[f'{seed}-{arm}' for arm in ARMS[track]], track=track, seed=seed)
    return result


def check_source_files(q, lock):
    manifest = json.loads((src/'manifest.json').read_bytes())
    assert digest(src/'manifest.json') == q['manifest'] == lock['manifest']
    assert digest(src/'Protocol.md') == lock['protocol']
    for name, expected in manifest['files'].items():
        assert digest(src/name) == expected, name
    previous = {'rapid/gait_reward.py':17, 'rapid/v3.py':19, 'rapid/placement.py':19, 'compare19.py':20,
                'toe/base_reward.py':20, 'toe/toe_reward.py':21, 'flight/gait_reward.py':20}
    for path, version in previous.items():
        assert digest(src/path) == digest(here.parent/f'p4e{version}/src'/path)
    assert digest(src/'flight/base_reward.py') == digest(src/'toe/base_reward.py')
    for detector in ('stride.py', 'measures.py', 'heel.py', 'detector.py', 'rules.json'):
        expected = digest(here.parent/'p4e20/src/toe'/detector)
        for name in SEEDS:
            assert digest(src/name.lower()/detector) == expected
    return manifest


def audit(archive):
    if not __debug__:
        raise RuntimeError('Run without optimization so validation checks are enabled.')
    assert len(set(archive.namelist())) == len(archive.namelist())
    q, lock = load(archive,'results'), load(archive,'lock')
    assert q == load(archive,'queue')
    expect(q, status='done', parallelism=3, planned_steps=120_000_000)
    expect(lock, seeds=SEEDS, starts=STARTS, required=3, max_steps=120_000_000)
    manifest = check_source_files(q, lock)
    jobs = q['jobs']
    assert set(q['cases']) == {f'{s}-{k}' for k,seeds in SEEDS.items() for s in seeds}
    assert list(jobs) == [f'{s}-{arm}' for s,arm in lock['order']]
    assert len(jobs) == 18 and set(jobs) == {f'{s}-{t}' for k,ss in SEEDS.items() for s in ss for t in ARMS[k]}
    assert sum(j['total'] for j in jobs.values()) == q['planned_steps']
    results = {name: [] for name in TABLES}
    origin = json.loads((src/'rapid/source.json').read_bytes())
    source_cfg = load(archive, 'source/Rapid/config')
    expect(source_cfg, run='p4e22', split='validation', seed=47401, steps=4*BLOCK, initial=SOURCE_WEIGHTS,
           checkpoint=origin['checkpoint'], source=origin['origin'], eval_starts=STARTS['Rapid'])
    source = check_panel('Rapid', load(archive,'source/Rapid/score'), load(archive,'source/Rapid/trajectories'),
                         origin['checkpoint'], 47401, 'source', results)
    assert q['source_walks'] == {'Rapid':source['walking']}
    summary = {}
    versions = []
    skipped = 0
    prefixes = {'source/Rapid/'}
    for track, seeds in SEEDS.items():
        summary[track] = 0
        for seed in seeds:
            panels = {}
            control, repair = ARMS[track]
            left = jobs[f'{seed}-{control}']
            right = jobs[f'{seed}-{repair}']
            for arm in (control,repair):
                prefix = f'{seed}/{arm}/'
                job = jobs[f'{seed}-{arm}']
                if arm == 'T1' and not panels['T0']['eligible']:
                    expect(job, seed=seed, stage='T1', total=4*BLOCK, status='ineligible')
                    assert not any(k.startswith(prefix) for k in archive.namelist())
                    skipped += 1
                    continue
                prefixes.add(prefix)
                panels[arm], spec = check_training(archive, prefix, track, seed, arm, job, manifest, origin, results)
                versions.append(spec)
            if repair in panels:
                assert left['initial'] == right['initial'] and left['rollout'] == right['rollout']
                if track == 'Toe':
                    assert left['ended'] <= right['started']
            decision = assess(track, seed, panels[control], panels.get(repair), source, results)
            assert decision == q['cases'][f'{seed}-{track}'] == load(archive, f'{seed}/{track}'), (seed, track)
            summary[track] += decision['passed']
    assert all(v == versions[0] for v in versions)
    assert q['summary'] == summary
    assert q['actual_steps'] == 120_000_000 - skipped*8_000_000 == sum(r['steps'] for r in results['Training-checks'])
    assert len(results['Training-checks']) == 18-skipped
    assert len(results['Gait-checks']) == 19-skipped
    assert len(results['Comparisons']) == 9 and len(results['Rapid-source']) == 6
    assert len(results['Matched-pairs']) == sum(r['matched'] or 0 for r in results['Comparisons'])
    trials = results['Validation-trials']
    assert len(trials) == 20*(19-skipped)
    # A given held-out start must be identical across all seeds and policies.
    assert len({r['start'] for r in trials}) == len({r['initial_hash'] for r in trials}) == 60
    assert len({(r['start'],r['initial_hash']) for r in trials}) == 60
    assert len({r['initial_weights'] for r in results['Training-checks']}) == 7
    assert len({job['rollout'] for job in jobs.values() if job['status']=='done'}) == 9
    for key in ('score.json','trajectories.json'):
        assert {k for k in archive.namelist() if k.endswith('/'+key)} == {p+key for p in prefixes}
    return q, results


def main():
    with ZipFile(here/'end.zip') as archive:
        q, results = audit(archive)
        out.mkdir(parents=True, exist_ok=True)
        for name, records in results.items():
            fields = list(records[0]) if records else ['track','seed','control','repair','start','initial_hash','speed_gap']
            if not records:
                assert name == 'Matched-pairs'
                fields.extend(k+'_'+arm for k in PAIR_FIELDS for arm in ('control', 'repair'))
            with (out/(name+'.csv')).open('w', newline='', encoding='utf-8') as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(records)
            print(name, len(records), 'rows')
        (out/'Queue.json').write_bytes(archive.read('results.json'))
    for row in results['Comparisons']:
        print(row['track'], row['seed'], row['target'], row['decision'], row['failed_tests'])
    elapsed = datetime.fromisoformat(q['ended']) - datetime.fromisoformat(q['start'])
    print('Verified', q['actual_steps'], 'steps in', elapsed, q['summary'])


if __name__ == '__main__':
    main()
