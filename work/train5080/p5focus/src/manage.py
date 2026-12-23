"""Run the four targeted Phase 5 checks once and stop after reporting."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

import psutil

HERE = Path(__file__).resolve().parent
ROOT = Path('.')
OUT, LOG, CK = (ROOT / section / 'p5focus' for section in ('results', 'logs', 'checkpoints'))
SEEDS = {'Rapid': 710002, 'Toe': 840001}
BUDGETS = dict.fromkeys(SEEDS, 2_000_000)
COUNTS = ('walking', 'maintained', 'tracking', 'joint', 'symptom_n', 'unscored')
DIGESTS = ('common_rollout', 'initial', 'first_rollout')
LIMIT = 2


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def log(*args):
    print(now(), *args, flush=True)


def safe(path):
    if not path.is_relative_to(ROOT) or '..' in path.parts or any(
            p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError(f'Unexpected path {path}')
    return path


def read(path):
    return json.loads(safe(path).read_bytes())


def sha(path):
    return sha256(safe(path).read_bytes()).hexdigest()


def encode(data):
    return json.dumps(data, indent=2, allow_nan=False) + '\n'


def publish(q):
    q['updated'] = q.get('ended') or now()
    tmp = safe(OUT / 'queue.json.tmp')
    path = safe(OUT / 'queue.json')
    tmp.write_text(encode(q), encoding='utf8')
    for i in range(25):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if i == 24:
                raise
            time.sleep(.04)


def plan():
    return {f'{track}-{stage}': dict(track=track, seed=seed, stage=stage,
                                    total=BUDGETS[track], status='waiting')
            for stage in ('Control', 'Variant') for track, seed in SEEDS.items()}


def verify_manifest():
    if not __debug__ or HERE != ROOT / 'training/p5focus' or Path(sys.prefix).resolve() != ROOT / '.venv':
        raise RuntimeError('Unexpected interpreter or working tree')
    if os.environ.get('USERNAME', '').lower() != 'local_runner':
        raise RuntimeError('Training account required')
    path = HERE / 'manifest.json'
    digest = sha(path)
    files = read(path)
    if not {'job.py', 'manage.py'} <= set(files):
        raise RuntimeError('Incomplete manifest')
    for name, expected in files.items():
        if sha(HERE / name) != expected:
            raise RuntimeError(f'File hash mismatch for {name}')
    return digest


def baseline():
    prev=ROOT/'results/p5ab'
    for k,digest in read(HERE/'source-lock.json').items():
        path = ROOT/'training/p5ab'/k if k=='manifest.json' else prev/k
        assert sha(path)==digest,k
    parent=read(prev/'results.json')
    assert parent['manifest']==sha(ROOT/'training/p5ab/manifest.json') and parent['status']=='done'
    src=read(HERE/'resume.json')
    good={}
    for t,k in [('Rapid','Rapid-A'),('Toe','Toe-B')]:
        assert read(prev/k/'state.json')['status']=='done'
        assert read(prev/k/'config.json')['seed']==SEEDS[t]
        ck=read(prev/k/'checkpoints.json')[-1]
        assert ck['steps']==2000000 and all(src[t][n]==ck[n] for n in ('weights','model','norm'))
        assert src[t]['path']==f'checkpoints/p5ab/{k}/step-2000000'
        for ext,col in [('.zip','model'),('.pkl','norm')]:
            assert sha((ROOT/src[t]['path']).with_suffix(ext))==ck[col]
        good[t]=parent['cases'][t]['baseline'] and parent['cases'][t]['paired']
    return good,sha(prev/'results.json')


def launch(key):
    env = dict(os.environ)
    for name in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
        env[name] = '1'
    cmd = [sys.executable, '-I', '-B', '-X', 'utf8', '-u', str(HERE / 'job.py'), key]
    with safe(LOG / (key + '.log')).open('xb') as stream:
        return subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT, close_fds=True)


def collect(key, job):
    s = read(OUT / key / 'state.json')
    if s['status'] != 'done' or s['steps'] != job['total'] or s['seed'] != job['seed']:
        raise ValueError(f'State mismatch for {key}')
    counts = {k: s[k] for k in COUNTS}
    if any(type(v) is not int or not 0 <= v <= 20 for v in counts.values()):
        raise ValueError(f'Invalid evaluation count for {key}')
    if (s['maintained'] + s['symptom_n'] + s['unscored'] != s['walking'] or
            s['joint'] > min(s['maintained'], s['tracking']) or s['tracking'] > s['walking']):
        raise ValueError(f'Inconsistent walking or speed counts for {key}')
    for k in DIGESTS:
        if not isinstance(s[k], str) or len(bytes.fromhex(s[k])) != 32:
            raise ValueError(f'Missing {k} digest for {key}')
    cfg=read(OUT/key/'config.json')
    t,mode=job['track'],job['stage']
    assert cfg['source']==read(HERE/'resume.json')[t] and cfg['source']['weights']==s['initial']
    assert cfg['tracking_multiplier']==(1.0 if t=='Rapid' else 1.5)
    assert cfg['slow_penalty_weight']==(.5 if key=='Rapid-Variant' else 0.)
    assert cfg['command_gain']==(2. if key=='Toe-Variant' else 1.)
    assert cfg['lr']==.000075 and cfg['envs']==128 and cfg['target_ramp_steps']==0
    assert cfg['eval_starts']==list(range(58010000 if t=='Rapid' else 58020000,58010020 if t=='Rapid' else 58020020))
    assert s['iterations']==313 and s['adam_steps']-s['initial_adam']==78130
    job.update({k: s[k] for k in (*COUNTS, *DIGESTS, 'steps')}, status='done', ended=now())
    log('Completed', key, counts)


def decisions(q):
    result = {}
    for track, seed in SEEDS.items():
        a, b = (q['jobs'][track + '-' + stage] for stage in ('Control', 'Variant'))
        ready = a['status'] == b['status'] == 'done'
        same_initial = a['initial'] == b['initial'] if ready else None
        same_rollout = a['common_rollout'] == b['common_rollout'] if ready else None
        same_full = a['first_rollout'] == b['first_rollout'] if ready else None
        paired = same_initial and same_rollout and same_full
        if ready:
            p, r = [read(OUT / f'{track}-{stage}' / 'score.json')['rows']
                    for stage in ('Control','Variant')]
            paired = paired and len(p)==len(r)==20 and all(
                (x['start'],x['initial_hash'],x['order'])==(y['start'],y['initial_hash'],y['order'])
                for x,y in zip(p,r))
        pa = a['joint']>=16 if ready else None
        pb = b['joint']>=16 if ready else None
        checks = dict(baseline=q['baseline'][track], paired=paired, Control=pa, Variant=pb)
        result[track] = dict(seed=seed, same_initial=same_initial, same_common_rollout=same_rollout,
                             same_first_rollout=same_full, passed=bool(paired and checks['baseline'] and (pa or pb)),
                             **checks)
    return result


def report(q):
    def verdict(v):
        return 'Unavailable' if v is None else ('Pass' if v else 'Fail')

    elapsed = datetime.fromisoformat(q['ended']) - datetime.fromisoformat(q['start'])
    lines = [
        '# Phase 5 · Walker2d targeted speed checks', '',
        f"Queue status **{q['status']}**. The run took {elapsed}. "
        f"Verified fits accounted for {q['verified_steps']:,} of {q['planned_steps']:,} scheduled steps.",
        '', q['message'], '',
        '| Case | Seed | Baseline | Pair integrity | Control | Variant | Decision |',
        '|---|---:|---|---|---|---|---|']
    for case, c in q['cases'].items():
        label = verdict(c['passed']) if c['paired'] else 'Review'
        checks = ' | '.join(verdict(c[k]) for k in ('baseline', 'paired', 'Control', 'Variant'))
        lines.append(f"| {case} | {c['seed']} | {checks} | {label} |")
    lines += [
        '', 'Each arm requires 16 of 20 valid walks with both repair retention and command following. '
        'The prior baseline and Preserve results must hold. Either successful arm can qualify its case.',
        '', 'Each pair resumes the same 4M adaptation endpoint, Rapid-A or Toe-B.  '
        'The first rollout is identical. The intervention applies after the initial neutral block.',
        '', '| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for key, job in q['jobs'].items():
        values = ' | '.join(str(job.get(k, '—')) for k in COUNTS)
        lines.append(f"| {key} | {job['status']} | {values} |")
    lines += ['', 'These results apply to two selected cases with one training seed each. '
              'Eligibility for Phase 6 also requires independent review.',
              '', '[Queue lock](lock.json) · [Full results](results.json) · [Design](Protocol.md)', '']
    return '\n'.join(lines)


def run(q):
    active = {}
    jobs = q['jobs']
    while True:
        for key, proc in list(active.items()):
            code = proc.poll()
            if code is None:
                continue
            del active[key]
            try:
                if code:
                    raise RuntimeError(f'Exit {code}. Check {key}.log')
                collect(key, jobs[key])
            except Exception:
                jobs[key].update(status='failed', ended=now(), error=traceback.format_exc())
                log(key, jobs[key]['error'])
        q.pop('capacity_wait', None)
        while len(active) < LIMIT:
            key = next((k for k, j in jobs.items() if j['status'] == 'waiting' and (j['stage']=='Control' or jobs[j['track']+'-Control']['status'] in ('done','failed'))), None)
            if key is None:
                break
            if psutil.virtual_memory().available < 5 * 2**30 or shutil.disk_usage(ROOT).free < 5 * 2**30:
                q['capacity_wait'] = 'Waiting for memory or disk space.'
                break
            try:
                proc = launch(key)
            except Exception:
                jobs[key].update(status='failed', ended=now(), error=traceback.format_exc())
                log(key, jobs[key]['error'])
                continue
            active[key] = proc
            jobs[key].update(status='running', pid=proc.pid, started=now())
            log('Started', key, proc.pid)
        publish(q)
        if not active and not any(j['status'] == 'waiting' for j in jobs.values()):
            return
        time.sleep(2)


def main():
    digest = verify_manifest()
    jobs = plan()
    if sys.argv[1:] == ['--check']:
        assert all(baseline()[0].values())
        log('Manifest and plan verified', digest, list(jobs))
        return
    if sys.argv[1:]:
        raise SystemExit('Expected no arguments or --check')
    for directory in (OUT, LOG, CK):
        safe(directory).mkdir(exist_ok=True)
    for path in (OUT / 'queue.json', OUT / 'results.json', OUT / 'Results.md',
                 *(folder / key for folder in (OUT, CK) for key in jobs),
                 *(LOG / (key + '.log') for key in jobs)):
        if safe(path).exists():
            raise FileExistsError(path)
    lock = dict(manifest=digest, order=list(jobs))
    with safe(OUT / 'lock.json').open('x', encoding='utf8') as f:
        f.write(encode(lock))
    q = dict(phase=5, pid=os.getpid(), jobs=jobs, manifest=digest, start=now(),
             planned_steps=sum(j['total'] for j in jobs.values()), parallelism=LIMIT,
             status='running', message='Matched control and variant continuations in progress.')
    try:
        q['baseline'], q['baseline_sha256'] = baseline()
        publish(q)
        if not all(q['baseline'].values()):
            raise ValueError('Preflight did not clear all baselines')
        run(q)
        if (verify_manifest() != digest or read(OUT / 'lock.json') != lock or
                baseline() != (q['baseline'], q['baseline_sha256'])):
            raise RuntimeError('Run configuration or baseline changed during training')
        q['cases'] = decisions(q)
        q['verified_steps'] = sum(j['total'] for j in jobs.values() if j['status'] == 'done')
        if any(j['status'] != 'done' for j in jobs.values()):
            status, message = 'failed', 'A technical failure requires review. See logs/p5focus.'
        elif not all(c['paired'] for c in q['cases'].values()):
            status, message = 'review', 'A paired integrity check failed. Review before interpreting outcomes.'
        else:
            passed = sum(c['passed'] for c in q['cases'].values())
            status, message = 'done', f'{passed}/2 cases passed all adaptation checks. This report covers the pilot only.'
        q.update(status=status, ended=now(), message=message)
        q['updated'] = q['ended']
        with safe(OUT / 'Results.md').open('x', encoding='utf8') as f:
            f.write(report(q))
        with safe(OUT / 'results.json').open('x', encoding='utf8') as f:
            f.write(encode(q))
        log(message)
    except BaseException:
        q.update(status='failed', ended=now(), message='Supervisor failure. Check logs/p5focus.',
                 error=traceback.format_exc())
        raise
    finally:
        publish(q)


if __name__ == '__main__':
    main()
