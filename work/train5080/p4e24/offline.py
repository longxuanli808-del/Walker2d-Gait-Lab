"""Audit archived 4E.24 or 4E.25 records and export CSVs after all checks pass.

Run python3 -B offline.py 24 or python3 -B offline.py 25. This checks scalar
measurements and recorded hashes. Raw telemetry and model files stay on the host.
"""
import csv
import json
import math
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'p4e22'
sys.path.insert(0, str(PREVIOUS))
# The existing scalar audit also derives matched cohorts, contrasts and decision
# thresholds independently, then checks them against the frozen compare19 scorer.
from verify_trials import (BASIC, BLOCK, CHECKS, PAIR_FIELDS, TRIAL_FIELDS, check_hash,
                           check_trial, expect, paired_metrics, score_panel, summarize)

TABLES = ('Training-checks', 'Gait-checks', 'Validation-trials', 'Matched-pairs', 'Comparisons')
PAIRS = {'Rapid': {('R0', 'R3'), ('RB', 'R3')}, 'Toe': {('T0', 'T2')},
         'Flight': {('F0', 'F1'), ('F0', 'F2')}}


def check_metrics(archive, folder, state, steps):
    samples = updates = 0
    rows = archive.read(folder + 'metrics.jsonl').splitlines()
    assert len(rows) == 313 * (steps // BLOCK), (folder, 'iteration count', len(rows))
    for i, line in enumerate(rows, 1):
        row = json.loads(line)
        assert all(math.isfinite(v) for v in row.values() if isinstance(v, float)), (folder, i)
        # Each 2M block uses 312 regular rollouts and one half-length rollout.
        rollout = 128 * (25 if i % 313 == 0 else 50)
        batches = math.ceil(rollout / 256) * 10
        samples += rollout
        updates += batches
        expect(row, steps=samples, iterations=i, adam_steps=updates,
               used_minibatches=batches, epochs_entered=10*i)
        if 'planned_minibatches' in row:
            expect(row, planned_minibatches=batches, short_update=False)
    assert samples == steps
    expect(state, **row)


def check_panel(job, starts, final, score, trace, tables):
    track, seed, arm = job['track'], job['seed'], job['stage']
    base = dict(track=track, seed=seed, arm=arm, steps=job['total'])
    assert len(set(starts)) == len(starts) == len(trace['episodes']) == len(score['rows']) == 20
    expect(trace, train_seed=seed, stage=arm, starts=starts, steps=job['total'], checkpoint=final)
    expect(score, seed=seed, stage=arm, steps=job['total'], total=20,
           trace_sha256=trace['sha256'], checkpoint=final)
    check_hash(trace['sha256'])
    for start, row, episode in zip(starts, score['rows'], trace['episodes']):
        expect(row, start=start)
        check_trial(track, row, episode)
        tables['Validation-trials'].append({**base, 'episode_steps': row['steps'],
                                            **{k: row.get(k) for k in TRIAL_FIELDS}})
    panel = score_panel(track, score, panel=starts, fresh=True)
    rows = panel['rows']
    expect(panel, full=sum(r['full'] for r in rows),
           checks={k: sum(bool(r[k]) for r in rows) for k in CHECKS})
    invalid = [r for r in rows if r['full'] and not r['gait']]
    gates = BASIC[1:] + (['ground'] if track == 'Flight' else [])
    failures = {k: sum(not r[k] for r in invalid) for k in gates}
    tables['Gait-checks'].append(dict(**base, trials=len(rows), completed=panel['full'],
        basic_walks=sum(r['basic_gait'] for r in rows), valid_walks=panel['walking'],
        strict_walks=panel['strict_walks'], affected=panel['symptom_n'], missing=panel['unscored'],
        early=len(rows)-panel['full'], completed_invalid=len(invalid),
        failed_checks=' | '.join(f'{k}={n}' for k, n in failures.items() if n)))
    return panel


def check_job(archive, prefix, run, job, tables):
    seed, arm, steps = job['seed'], job['stage'], job['total']
    folder = f'{prefix}{seed}/{arm}/'

    def read(name):
        return json.loads(archive.read(folder + name + '.json'))

    cfg, state, checkpoints, summary = map(read, ('config', 'state', 'checkpoints', 'summary'))
    expect(job, total={'p4e24': 4_000_000, 'p4e25': 8_000_000}[run], status='done')
    expect(cfg, run=run, seed=seed, group=arm, steps=steps, split='development' if run=='p4e24' else 'validation', envs=128,
           rollout=50, last_of_each_2M=25, epochs=10, batch_size=256)
    expect(state, run=run, seed=seed, stage=arm, steps=steps, total=steps,
           status='done', checkpoints=checkpoints, iterations=313*(steps//BLOCK))
    check_metrics(archive, folder, state, steps)
    for key in ('initial', 'common_rollout', 'first_rollout'):
        check_hash(state[key])
    assert [c['steps'] for c in checkpoints] == list(range(0, steps+1, BLOCK))
    for c in checkpoints:
        for key in ('model', 'norm', 'weights'):
            check_hash(c[key])
    expect(state, initial=checkpoints[0]['weights'])
    expect(cfg, restart_at=BLOCK)
    expect(state, restart_weights=checkpoints[1]['weights'])
    check_hash(state['restart_rollout'])
    final = checkpoints[-1]
    panel = check_panel(job, cfg['eval_starts'], final, read('score'), read('trajectories'), tables)
    expect(summary, stage=arm, seed=seed, steps=steps, reloaded=True,
           iterations=state['iterations'], adam_steps=state['adam_steps'], trace_sha256=panel['trace_sha256'])
    for key in ('initial', 'restart_weights', 'common_rollout', 'first_rollout'):
        if key in summary:
            expect(summary, **{key: state[key]})
    expect(state, walking=panel['walking'], strict_walks=panel['strict_walks'], symptom_n=panel['symptom_n'])
    for key, value in dict(initial=state['initial'], rollout=state['common_rollout'],
                           walking=panel['walking'], strict=panel['strict_walks']).items():
        if key in job:
            expect(job, **{key: value})
    tables['Training-checks'].append(dict(track=job['track'], seed=seed, arm=arm, steps=steps,
        iterations=state['iterations'], adam_updates=state['adam_steps'], elapsed_s=state['elapsed'],
        lr=cfg['lr'], reward=cfg['reward_arm'], initial_weights=state['initial'],
        restart_weights=state.get('restart_weights'), first_rollout=state['first_rollout'],
        common_rollout=state['common_rollout'], model=final['model'], normalization=final['norm'],
        trajectory=panel['trace_sha256']))
    return panel, state['initial'], state['common_rollout']


def audit(archive, phase):
    if not __debug__:
        raise RuntimeError('Run without Python optimization so all validation checks are enabled.')
    run = f'p4e{phase}'
    names = archive.namelist()
    assert len(names) == len(set(names)), 'Duplicate names in archive'
    prefix = '' if 'queue.json' in names else f'results/{run}/'
    q = json.loads(archive.read(prefix + 'queue.json'))
    assert q == json.loads(archive.read(prefix + 'results.json')), 'Queue and results disagree'
    expect(q, status='done')
    jobs = q['jobs']
    assert jobs and q['contrasts'] and set(q['contrasts']) == set(q['cases'])
    budget = sum(j['total'] for j in jobs.values())
    for key in ('planned_steps', 'actual_steps'):
        if key in q:
            expect(q, **{key: budget})
    lock = json.loads(archive.read(prefix + 'lock.json')) if prefix + 'lock.json' in names else {}
    panels = dict(lock.get('starts', {})) if isinstance(lock.get('starts'), dict) else {}
    initial_hashes = {}
    used = set()
    variants = {}
    tables = {name: [] for name in TABLES}
    records = {}
    for key, job in jobs.items():
        assert key == f"{job['seed']}-{job['stage']}", key
        try:
            records[key] = check_job(archive, prefix, run, job, tables)
            rows = records[key][0]['rows']
            starts = [row['start'] for row in rows]
            assert starts == panels.setdefault(job['track'], starts), (key, 'validation panel')
            for row in rows:
                prior = initial_hashes.setdefault(row['start'], row['initial_hash'])
                assert prior == row['initial_hash'], (key, 'inconsistent start', row['start'])
        except (AssertionError, KeyError, ValueError) as error:
            raise ValueError(f'{run} job {key} failed validation: {error}') from error
    for key, arms in q['contrasts'].items():
        left, right = arms
        assert left != right, key
        track, seed = jobs[left]['track'], jobs[left]['seed']
        expect(jobs[right], track=track, seed=seed)
        pair = (jobs[left]['stage'], jobs[right]['stage'])
        assert pair in PAIRS[track] and (track, seed, pair) not in used, key
        used.add((track, seed, pair))
        variants.setdefault(track, set()).add(pair)
        a, initial, rollout = records[left]
        b, other_initial, other_rollout = records[right]
        assert (initial, rollout) == (other_initial, other_rollout), (key, 'paired initialization')
        pairs = []
        decision = paired_metrics(track, seed, a, b, pairs)
        assert q['cases'][key] == dict(decision, track=track, seed=seed, arms=arms), (key, 'comparison')
        summary = summarize(track, seed, a, b, decision)
        del summary['skipped'], summary['source_repair_pass']
        tables['Comparisons'].append(dict(case=key, **summary))
        tables['Matched-pairs'].extend(dict(case=key, **p) for p in pairs)
    assert {j for arms in q['contrasts'].values() for j in arms} == set(jobs), 'Unpaired jobs'
    for track, pairs in variants.items():
        if run == 'p4e25':
            assert len(pairs) == 1, (track, 'expected one selected pair')
        else:
            assert pairs == PAIRS[track], (track, 'incomplete set of comparisons')
    assert sum(r['steps'] for r in tables['Training-checks']) == budget
    assert len(tables['Validation-trials']) == 20 * len(jobs)
    assert len(tables['Matched-pairs']) == sum(c['matched'] for c in tables['Comparisons'])
    return q, tables


def export(tables, out):
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        if rows:
            fields = list(rows[0])
        else:
            assert name == 'Matched-pairs'
            fields = 'case track seed control repair start initial_hash speed_gap'.split()
            fields.extend(f'{k}_{side}' for k in PAIR_FIELDS for side in ('control', 'repair'))
        with (out / f'{name}.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        print(name, len(rows), 'rows')


def main():
    if sys.argv[1:] not in (['24'], ['25']):
        raise SystemExit('Usage: python3 -B offline.py 24|25')
    phase = sys.argv[1]
    folder = HERE.parent / f'p4e{phase}'
    scorer = folder / 'src/compare19.py'
    if scorer.exists() and scorer.read_bytes() != (PREVIOUS / 'src/compare19.py').read_bytes():
        raise ValueError('The phase scorer differs from the frozen 4E.22 scorer.')
    with ZipFile(folder / 'end.zip') as archive:
        q, tables = audit(archive, phase)
    export(tables, HERE.parents[2] / 'outputs/Train5080' / f'Phase4E{phase}')
    steps = sum(j['total'] for j in q['jobs'].values())
    print(f"Verified 4E.{phase} with {steps:,} steps and {len(q['cases'])} comparisons.")


if __name__ == '__main__':
    main()
