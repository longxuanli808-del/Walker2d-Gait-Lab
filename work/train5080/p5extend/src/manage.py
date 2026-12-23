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
OUT, LOG, CK = (ROOT / section / 'p5extend' for section in ('results', 'logs', 'checkpoints'))
SEEDS = {'Rapid': 710002, 'Toe': 840001}
BUDGETS = dict.fromkeys(SEEDS, 6_000_000)
COUNTS = ('walking', 'maintained', 'tracking', 'joint', 'symptom_n', 'unscored')
DIGESTS = ('common_rollout', 'initial', 'first_rollout')
LIMIT = 4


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
    if not __debug__ or HERE != ROOT / 'training/p5extend' or Path(sys.prefix).resolve() != ROOT / '.venv':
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


def starts(track):
    first={'Rapid':62010000,'Toe':62020000}[track]
    return list(range(first,first+20))


def baseline():
    for name,digest in read(HERE/'source-lock.json').items():
        assert sha(ROOT/name)==digest,name
    src=read(HERE/'resume.json')
    parent=read(ROOT/'results/p5pair/results.json')
    for run in ('p5pair','p5focus'):
        result=read(ROOT/'results'/run/'results.json')
        assert result['manifest']==sha(ROOT/'training'/run/'manifest.json') and result['status']=='done'
        assert all(result['cases'][t]['paired'] and result['cases'][t]['baseline'] for t in SEEDS)
    assert set(src)==set(plan())
    for key,job in plan().items():
        t=job['track']
        run='p5pair' if key=='Rapid-Variant' else 'p5focus'
        name='Toe-Control' if t=='Toe' else key
        prev=ROOT/'results'/run/name
        state=read(prev/'state.json')
        cfg=read(prev/'config.json')
        assert state['status']=='done' and cfg['seed']==SEEDS[t] and cfg['command_gain']==1.
        assert cfg['lr']==.000075 and cfg['tracking_multiplier']==(1. if t=='Rapid' else 1.5)
        assert state['adam_steps']==(703170 if t=='Rapid' else 546910)
        ck=read(prev/'checkpoints.json')[-1]
        assert ck['steps']==2000000 and ck['weights']==read(prev/'summary.json')['checkpoint']['weights']
        assert src[key]==dict(**ck,seed=SEEDS[t],path=f'checkpoints/{run}/{name}/step-2000000',
                              cumulative_steps=18000000 if t=='Rapid' else 14000000)
        for ext,col in [('.zip','model'),('.pkl','norm')]:
            assert sha((ROOT/src[key]['path']).with_suffix(ext))==ck[col]
        assert not set(starts(t)).intersection(cfg['eval_starts'])
    a=read(ROOT/'results/p5focus/Rapid-Control/state.json')
    b=read(ROOT/'results/p5pair/Rapid-Variant/state.json')
    assert all(a[d]==b[d] for d in DIGESTS)
    assert src['Toe-Control']==src['Toe-Variant']
    return {t:parent['cases'][t]['baseline'] and parent['cases'][t]['paired'] for t in SEEDS},sha(ROOT/'results/p5pair/results.json')


def evaluation_dir(key,step):
    return OUT/key if step==6000000 else OUT/key/f'eval-{step}'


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
    assert cfg['source']==read(HERE/'resume.json')[key] and cfg['source']['weights']==s['initial']
    assert cfg['manifest']==sha(HERE/'manifest.json') and cfg['eval_starts']==starts(t)
    assert cfg['tracking_multiplier']==(1.0 if t=='Rapid' else 1.5)
    assert cfg['speed_penalty_weight']==(2. if key=='Rapid-Variant' else 0.)
    assert cfg['command_gain']==1. and cfg['eval_command_gain']==(2. if key=='Toe-Variant' else 1.)
    assert cfg['lr']==.000075 and cfg['envs']==128 and cfg['target_ramp_steps']==0
    assert cfg['reset_base']==(63010000 if t=='Rapid' else 63020000)
    assert s['iterations']==939 and s['adam_steps']-s['initial_adam']==234390
    assert s['initial_adam']==(703170 if t=='Rapid' else 546910)
    assert [r['steps'] for r in s['evaluations']]==[2000000,4000000,6000000]
    ck=read(OUT/key/'checkpoints.json')
    assert [e['steps'] for e in ck]==[0,2000000,4000000,6000000]
    for i,r in enumerate(s['evaluations'],1):
        folder=evaluation_dir(key,r['steps'])
        sm=read(folder/'summary.json')
        score=read(folder/'score.json')
        assert sm['independently_rescored'] and sm['checkpoint']==ck[i]
        assert sm['trace_sha256']==score['trace_sha256']==sha(folder/'trajectories.npz')
        assert all(sm[h]==score[h] for h in COUNTS) and all(sm[h]==r[h] for h in r)
        assert sm['eval_command_gain']==cfg['eval_command_gain'] and sm['command_gain']==1.
    assert all(score[h]==s[h] for h in COUNTS)
    job['evaluations']=s['evaluations']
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
        paired = ready and (track=='Rapid' or (same_initial and same_rollout and same_full))
        if ready:
            for step in (2000000,4000000,6000000):
                paths=[evaluation_dir(track+'-'+stage,step) for stage in ('Control','Variant')]
                p, r = [read(f/'score.json')['rows'] for f in paths]
                paired = paired and len(p)==len(r)==20 and all(
                    (x['start'],x['initial_hash'],x['order'])==(y['start'],y['initial_hash'],y['order'])
                    for x,y in zip(p,r))
                if track=='Toe':
                    ca,cb=[read(f/'summary.json') for f in paths]
                    paired=paired and ca['checkpoint']['weights']==cb['checkpoint']['weights'] and all(
                        ca[h]==cb[h] for h in ('norm_stats_sha256','neutral_sha256'))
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
        '# Phase 5 · Walker2d extended speed checks', '',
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
        '', 'Rapid continues two matched branches. Toe repeats one training path with two evaluation gains. '
        'Only the final 6M extension endpoint determines eligibility.',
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
            key = next((k for k, j in jobs.items() if j['status'] == 'waiting'), None)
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
            status, message = 'failed', 'A technical failure requires review. See logs/p5extend.'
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
        q.update(status='failed', ended=now(), message='Supervisor failure. Check logs/p5extend.',
                 error=traceback.format_exc())
        raise
    finally:
        publish(q)


if __name__ == '__main__':
    main()
