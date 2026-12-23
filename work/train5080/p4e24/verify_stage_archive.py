"""Verify completed 4E.24 and 4E.25 archives without changing training or scoring."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from link import out, download
from offline import HERE, PREVIOUS, audit, export, expect
from src.experiment import (SEEDS, START, ARMS, STEPS, NAMES, design,
                            read, select, sha, validate)

SOURCE = HERE / 'src'
PIN = '849072014888cef83acc88e8ba38ad0d654bfa15c5086a433d132879d46711e3'


def verify_source():
    if not __debug__:
        raise RuntimeError('All Python assertions must be enabled.')
    validate()
    assert sha(SOURCE / 'manifest.json') == PIN
    for file, digest in read(SOURCE / 'manifest.json').items():
        assert sha(SOURCE / file) == digest, file
    assert sha(SOURCE / 'compare19.py') == sha(PREVIOUS / 'src/compare19.py')


def check_plan(n, q, lock, prior=None):
    choice = None
    if n == 25:
        assert hashlib.sha256(prior).hexdigest() == lock['screen']
        previous = json.loads(prior)
        expect(previous, status='done', phase=24, manifest=PIN)
        choice = select(previous)
        assert choice == previous['selection'] == q['selection']
    jobs, pairs = design(n, choice)
    expect(lock, phase=n, manifest=PIN, seeds=SEEDS[n], protocol=sha(SOURCE / 'Protocol.md'),
           selection=choice, order=list(jobs), contrasts=pairs, steps=STEPS[n],
           starts={k:list(range(s,s+20)) for k,s in START[n].items()},
           required=3 if n == 25 else None)
    expect(q, phase=n, manifest=PIN, contrasts=pairs, parallelism=3,
           planned_steps=len(jobs)*STEPS[n])
    assert set(q['jobs']) == set(jobs)
    for key, expected in jobs.items():
        expect(q['jobs'][key], **{k:v for k,v in expected.items() if k != 'status'})


def folder(n):
    return HERE.parent / f'p4e{n}'


def archive(n):
    path = folder(n) / 'end.zip'
    if path.is_file():
        return ZipFile(path)
    return download(n, extras="""
assert read(d/'results.json')['status']=='done' and (d/'Review.md').is_file()
assert read(d/'results.json')==read(d/'queue.json')
""")


def write_once(path, data):
    if path.exists():
        assert path.read_bytes() == data, path
    else:
        with path.open('xb') as stream:
            stream.write(data)


def held_screen(q, tables, receipt, raw):
    assert receipt['screen_finished_and_stopped'] and not receipt['active_pids']
    assert not receipt['phase25_started'] and receipt['phase25_steps'] == 0
    assert receipt['result_sha256'] == hashlib.sha256(raw).hexdigest()
    assert receipt['manifest'] == PIN and receipt['fits_done'] == len(q['jobs'])
    lines = [
        '# Walker2d · 4E.24 development screen',
        '',
        '**Stopped after screening.** The researcher requested a review before validation. '
        'The supervisor completed 4E.24 and the hold marker blocked 4E.25 before any validation job started. '
        'The original plan and automatic rankings remain in the archive. This decision supersedes the automatic handoff in that plan.',
        '',
        'Sixteen models ran for 4 million steps each. There were 320 evaluation trials and 10 comparisons. '
        'Each track used two training seeds. Within each seed the two Rapid comparisons share R3 and the two Flight comparisons share F0. '
        'The comparisons within a seed are dependent.',
        '',
        '## Screening outcomes',
        '',
        'Each side needs 16 valid walks out of 20. At least 10 starts must have valid walks on both sides with speeds within 0.20 m/s. '
        'The table identifies which side fell short and suppresses effect estimates for ineligible comparisons.',
        '',
        '| Track | Seed | Control → repair | Walks /20 | Matches | Outcome |',
        '|---|---:|---|---:|---:|---|',
    ]
    for name in NAMES:
        for row in sorted((r for r in tables['Comparisons'] if r['track']==name),
                          key=lambda r:(r['seed'], r['control'], r['repair'])):
            a, b = row['control_walks'], row['repair_walks']
            reason = row['decision']
            if min(a,b)<16:
                sides = ' and '.join(x for x,v in [('Control',a),('Repair',b)] if v<16)
                reason = f'{sides} below 16 walks'
            elif reason == 'no baseline':
                reason = 'Too few affected control walks'
            elif reason == 'no match':
                reason = 'Too few speed matches'
            elif name == 'Flight' and reason in ('passed','missed','low baseline'):
                measures = q['cases'][row['case']]['measures']
                u, v = measures['unloaded']
                reason = f"{reason.capitalize()} ({u:.3%} → {v:.3%})"
            elif reason in ('passed','missed','low baseline'):
                reason = f"{reason.capitalize()} ({row['target'].replace('->', ' → ')})"
            lines.append(f"| {name} | {row['seed']} | {row['control']} → {row['repair']} | "
                         f"{a} → {b} | {row['matched']} | {reason} |")
    for case in q['cases'].values():
        if case['track'] == 'Flight' and case['status']=='low baseline':
            delta = case['measures']['drop_pp']
            rel = case['measures']['relative_drop']
            if delta is not None and rel is not None:
                lines += ['', f"Of {case['matched']} speed-matched starts for seed {case['seed']}, "
                          f"{case['hits'][0]} exceeded 10% unsupported time before the change and "
                          f"{case['hits'][1]} afterward. Mean unsupported time fell by {delta:.3f} percentage points "
                          f"({rel:.2%} relative). The control mean was below 5%, so even removing all unsupported time "
                          "could not meet the prespecified five-percentage-point reduction."]
    lines += ['', '## Models below the walking threshold', '',
              'Early stops and full-length trials are counted separately. Several checks can fail on one completed trial.',
              '', '| Seed | Arm | Valid | Early stops | Completed with invalid gait | Failed checks on completed trials |',
              '|---:|---|---:|---:|---:|---|']
    for item in sorted(tables['Gait-checks'], key=lambda r:(r['seed'],r['arm'])):
        if item['valid_walks'] >= 16:
            continue
        assert item['valid_walks']+item['early']+item['completed_invalid']==20
        checks = item['failed_checks'].replace(' | ', ', ') or '—'
        lines.append(f"| {item['seed']} | {item['arm']} | {item['valid_walks']} | {item['early']} | "
                     f"{item['completed_invalid']} | {checks} |")
    lines += ['', '[Stop verification](Stop-check.json) · [Original protocol](Protocol.md) · '
              '[Run lock](lock.json) · [Numerical records](results.json)']
    return '\n'.join(lines)


def collect(n, prior):
    with archive(n) as z:
        assert z.testzip() is None
        raw = z.read('results.json')
        q = json.loads(raw)
        check_plan(n, q, json.loads(z.read('lock.json')), prior)
        q, tables = audit(z, str(n))
        if n == 24:
            assert q['selection'] == select(q)
        counts = {k:sum(c['passed'] for c in q['cases'].values() if c['track']==k) for k in NAMES}
        expect(q, summary=counts)
        assert len(tables['Validation-trials']) == {24:320, 25:360}[n]
        assert len({job['initial'] for job in q['jobs'].values()}) == {24:6, 25:9}[n]
        for job in q['jobs'].values():
            code, source = ARMS[job['stage']]
            f = f"{job['seed']}/{job['stage']}/config.json"
            expect(json.loads(z.read(f)), reward_arm=code, reward_sha256=sha(SOURCE / source),
                   reset_base=job['seed'], lr=.0003)
        target = out / f'Phase4E{n}'
        target.mkdir(exist_ok=True)
        for file in ('Protocol.md', 'manifest.json'):
            write_once(target / file, (SOURCE / file).read_bytes())
        for file in ('results.json', 'lock.json'):
            write_once(target / file, z.read(file))
        export(tables, target)
        review = z.read('Review.md').decode('utf-8').replace('\r\n','\n')
        review = review.replace('../../training/p4e24/Protocol.md', 'Protocol.md')
        write_once(target / 'Review.md', review.encode())
        if n == 24:
            review = held_screen(q, tables, read(target / 'Stop-check.json'), raw)
        text = [review.rstrip(), '', '## Audit details', '',
                'The independent scalar check reproduced the walk classifications, same-start speed matches and decisions. Each policy used 20 starts. Shared arms contribute one evaluation panel each.',
                '', '| Comparison | Unmet checks |', '|---|---|']
        for c in tables['Comparisons']:
            failures = c['failed_tests'].replace(' | ', ', ') or 'None'
            text.append(f"| {c['case']} | {failures} |")
        text += ['', ' · '.join(f"[{('Screening trials' if n==24 and key=='Validation-trials' else key.replace('-', ' '))}]({key}.csv)" for key in tables), '']
        write_once(target / 'Results.md', '\n'.join(text).encode())
        print(f"Verified 4E.{n}", counts, target / 'Results.md')
        return raw


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('through', choices=[24,25], type=int)
    args = parser.parse_args()
    verify_source()
    prior = collect(24, None)
    if args.through == 25:
        collect(25, prior)
