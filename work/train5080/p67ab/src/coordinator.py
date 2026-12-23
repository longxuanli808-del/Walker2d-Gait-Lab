"""Independent promotion and paired training coordinator."""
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
OUT, LOG, CK = (ROOT / section / 'p67ab' for section in ('results', 'logs', 'checkpoints'))
SEEDS = {'Rapid': 710002, 'Toe': 840001, 'Flight': 830002}
BUDGETS = dict.fromkeys(SEEDS, 10_000_000)
COUNTS = ('walking', 'maintained', 'tracking', 'joint', 'symptom_n', 'unscored')
DIGESTS = ('common_rollout', 'initial', 'first_rollout')
LIMIT = 3


sys.path.insert(0,str(HERE))
import secrets
import speed_task
PREV=ROOT/'results/p5adapt'
P5=ROOT/'results/p5ab'
P5_CODE=ROOT/'training/p5ab'
P5_PIN='bc0b4198f641547aced8eaf5e830a25ab33b0f1531f6e91f7a8ef56fdb491e24'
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


def verify_manifest():
    if not __debug__ or HERE != ROOT / 'training/p67ab' or Path(sys.prefix).resolve() != ROOT / '.venv':
        raise RuntimeError('Unexpected interpreter or working tree')
    if os.environ.get('USERNAME', '').lower() != 'local_runner':
        raise RuntimeError('Training account required')
    path = HERE / 'manifest.json'
    digest = sha(path)
    files = read(path)
    if not {'job.py', 'coordinator.py'} <= set(files):
        raise RuntimeError('Incomplete manifest')
    for name, expected in files.items():
        if sha(HERE / name) != expected:
            raise RuntimeError(f'File hash mismatch for {name}')
    return digest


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
    job.update({k: s[k] for k in (*COUNTS, *DIGESTS, 'steps')}, status='done', ended=now())
    log('Completed', key, counts)


def once(f,val):
    with safe(f).open('x',encoding='utf8') as fd:fd.write(encode(val))

def gate(pilot,t):
    arms=[pilot['jobs'][t+'-'+k] for k in 'AB']
    if any(j['status']=='failed' for j in arms):
        return dict(eligible=False,reason='Training failure')
    if not all(j['status']=='done' for j in arms):return None
    assert pilot['manifest']==P5_PIN==sha(P5_CODE/'manifest.json')
    for k,h in read(P5_CODE/'source-lock.json').items():
        path=ROOT/'training/p5adapt'/k if k=='manifest.json' else PREV/k
        assert sha(path)==h,k
    assert pilot['baseline_sha256']==sha(PREV/'baseline/summary.json')
    old=read(PREV/'results.json')
    assert old['status']=='done'
    src=read(P5_CODE/'resume.json')[t]
    assert src['weights']==read(PREV/(t+'-Respond')/'checkpoints.json')[-1]['weights']
    starts=[]
    for k,j in zip('AB',arms):
        f=P5/(t+'-'+k)
        state=read(f/'state.json')
        cfg=read(f/'config.json')
        assert state['status']=='done' and state['steps']==2000000
        assert j['seed']==cfg['seed']==SEEDS[t] and cfg['source']==src
        assert cfg['tracking_multiplier']==(1. if k=='A' else 1.5)
        assert cfg['lr']==.000075 and cfg['target_ramp_steps']==0 and cfg['envs']==128
        assert all(state[n]==j[n] for n in (*COUNTS,*DIGESTS))
        score=read(f/'score.json')
        assert all(score[n]==j[n] for n in COUNTS)
        assert score['trace_sha256']==sha(f/'trajectories.npz')
        starts.append([(r['start'],r['initial_hash'],r['order']) for r in score['rows']])
        assert [r[0] for r in starts[-1]]==[56_000_000+10000*(list(SEEDS).index(t)+1)+i for i in range(20)]
        assert j['joint']==sum(r['joint'] for r in score['rows'])
    assert starts[0]==starts[1]
    review=read(HERE/'review.json')
    for key in {'Rapid':['R0','R3'],'Toe':['T0','T1'],'Flight':['F0','F1']}[t]:
        assert sha(PREV/'baseline'/key/'trajectories.npz')==review['trajectory_hashes'][key]
    a,b=arms
    archive=old['cases'][t]
    feedback=PREV/(t+'-Preserve')/'score.json'
    assert read(feedback)['trace_sha256']==sha(feedback.with_name('trajectories.npz'))
    checks=dict(archive=pilot['baseline'][t] and archive['baseline'] and archive['paired'],
                review=review['cases'][t]['passed'],preserve=archive['preserve'],
                parity=a['initial']==b['initial']==src['weights'] and a['common_rollout']==b['common_rollout'] and a['first_rollout']!=b['first_rollout'],
                respond=max(a['joint'],b['joint'])>=16)
    return dict(eligible=all(checks.values()),checks=checks,reason=', '.join(k for k,v in checks.items() if not v),
                passed_arms=[k for k,j in zip('AB',arms) if j['joint']>=16],feedback_sha256=sha(feedback),
                probes={k:sha(P5/(t+'-'+k)/'score.json') for k in 'AB'})

def validate_bundle(packet,t,approval):
    assert packet['track']==t and packet['feedback_sha256']==approval['feedback_sha256']
    assert packet['editor_lock']==sha(HERE/'editor.json')
    assert set(packet['arms'])==set('UCHF')
    for name,entry in packet['arms'].items():
        coef=speed_task.validate(entry['edit'])
        if name=='U':
            assert coef==speed_task.U and entry['reply']==None and entry['prompt']==None
        else:
            assert json.loads(entry['reply'])==coef
            assert sha256(entry['prompt'].encode()).hexdigest()==entry['prompt_sha256']
            assert entry['session'] and entry['attempt']==1
    assert len({packet['arms'][k]['session'] for k in 'CHF'})==3
    return packet

def configuration(key,digest):
    lock=read(OUT/'lock.json')
    assert digest==lock['manifest']
    t=lock['slots'][key]
    cfg=read(OUT/(t+'.ready.json'))
    assert cfg['packet_sha256']==sha(OUT/(t+'.packet.json'))
    grant=read(OUT/(t+'.gate.json'))
    assert grant['eligible'] and cfg['gate_sha256']==sha(OUT/(t+'.gate.json'))
    pkt=validate_bundle(read(OUT/(t+'.packet.json')),t,grant)
    arm=next(k for k,v in lock['assignments'][t].items() if v==key)
    return t,SEEDS[t],pkt['arms'][arm]['edit']

def assess(t,ids,lock):
    path=OUT/(t+'.scores.json')
    with safe(LOG/(t+'.blind.log')).open('xb') as fd:
        subprocess.run([sys.executable,'-I','-B','-X','utf8',str(HERE/'score_only.py'),str(path),
            *(str(OUT/'blind'/k) for k in sorted(ids))],cwd=HERE,stdin=subprocess.DEVNULL,
            stdout=fd,stderr=subprocess.STDOUT,check=True,timeout=200)
    once(OUT/(t+'.sealed.json'),dict(scored=now(),sha256=sha(path)))
    import blind
    report,text=blind.unblind(read(path),lock['assignments'][t])
    assert report['track']==t
    once(OUT/(t+'.results.json'),report)
    with safe(OUT/(t+'.md')).open('x',encoding='utf8') as f:f.write(text)

def stop_case(q,t,why,fault=False):
    q['tracks'][t].update(status='failed' if fault else 'held',message=why,ended=now())
    for j in q['jobs'].values():
        if j['track']==t and j['status']=='waiting':j.update(status='held')
    log(t,'held',why)

def advance(q,lock,pilot,t):
    row=q['tracks'][t]
    if row['status'] in ('held','done','failed'):return
    ids=[k for k,j in q['jobs'].items() if j['track']==t]
    if row['status']=='waiting':
        check=gate(pilot,t)
        if check is None:return
        once(OUT/(t+'.gate.json'),check)
        row['gate']=check
        if not check['eligible']:return stop_case(q,t,'Pilot check: '+check['reason'])
        row.update(status='editing',message='Waiting for isolated editor replies.',eligible_at=now())
        log(t,'ready for editing')
    if row['status']=='editing':
        src=OUT/(t+'.packet.json')
        if not src.exists():return
        if read(src).get('invalid'):return stop_case(q,t,'Editor returned invalid output.')
        validate_bundle(read(src),t,row['gate'])
        once(OUT/(t+'.ready.json'),dict(gate_sha256=sha(OUT/(t+'.gate.json')),packet_sha256=sha(src),at=now()))
        row.update(status='ready',message='Edits locked.')
    if row['status'] in ('ready','running'):
        group=[q['jobs'][i] for i in ids]
        if any(j['status']=='failed' for j in group):return stop_case(q,t,'Worker failure.',True)
        if not all(j['status']=='done' for j in group):return
        assert all(len({j[k] for j in group})==1 for k in ('common_rollout','initial'))
        assert verify_manifest()==q['manifest'] and read(OUT/'lock.json')==lock
        row.update(status='scoring',message='Blinded scores in progress.')
        publish(q)
        assess(t,ids,lock)
        row.update(status='done',message='Phase 7 scored.',ended=now())

def run(q,lock):
    active={}
    while True:
        pilot=read(P5/'queue.json')
        for k,proc in list(active.items()):
            code=proc.poll()
            if code is None:continue
            del active[k]
            try:
                if code:raise RuntimeError('Nonzero worker exit '+str(code))
                collect(k,q['jobs'][k])
            except Exception:
                q['jobs'][k].update(status='failed',error=traceback.format_exc(),ended=now())
                log(k,traceback.format_exc())
        for t in SEEDS:
            try:advance(q,lock,pilot,t)
            except Exception:
                log(t,traceback.format_exc())
                stop_case(q,t,'Review logs for a technical failure.',True)
        remaining=sum(j['status'] in ('waiting','running') for j in pilot['jobs'].values())
        capacity=LIMIT-min(LIMIT,remaining)
        while len(active)<capacity and psutil.virtual_memory().available>4*2**30 and shutil.disk_usage(ROOT).free>5*2**30:
            opts=[k for k,j in q['jobs'].items() if j['status']=='waiting' and q['tracks'][j['track']]['status'] in ('ready','running')]
            if not opts:break
            def work(k):
                t=q['jobs'][k]['track']
                return sum(q['jobs'][a]['track']==t for a in active)
            k=min(opts,key=work)
            job=q['jobs'][k]
            try:
                proc=launch(k)
                job.update(status='running',pid=proc.pid,started=now())
                active[k]=proc
                q['tracks'][job['track']].update(status='running',message='Training matched conditions.')
            except Exception:
                job.update(status='failed',error=traceback.format_exc())
                stop_case(q,job['track'],'Launch failed.',True)
        publish(q)
        if not active and all(r['status'] in ('held','failed','done') for r in q['tracks'].values()):break
        time.sleep(2)

def main():
    digest=verify_manifest()
    assert sha(P5_CODE/'manifest.json')==P5_PIN
    for track in SEEDS:
        for source in {'Rapid':('R0','R3'),'Toe':('T0','T1'),'Flight':('F0','F1')}[track]:
            assert sha(PREV/'baseline'/source/'trajectories.npz')==read(HERE/'review.json')['trajectory_hashes'][source]
    if sys.argv[1:]==['--check']:
        import blind
        from vec import _make_env
        import numpy as np
        for t,seed in SEEDS.items():
            with _make_env('Walker2d-v5',(t,.5,.02),0,128) as e:
                obs,_=e.reset(seed=seed)
                assert len(obs)==18 and np.isfinite(e.step(np.ones(6,dtype='f')*.025)[1])
        print('Stage 6 reward wrappers, stage 7 imports and locked files OK',digest)
        return
    assert not sys.argv[1:] and not any(OUT.iterdir()) and not any(CK.iterdir())
    ids={t:[secrets.token_hex(12) for _ in range(4)] for t in SEEDS}
    slots={k:t for t,g in ids.items() for k in g}
    assign={t:dict(zip('UCHF',secrets.SystemRandom().sample(g,4))) for t,g in ids.items()}
    lock=dict(manifest=digest,slots=slots,assignments=assign,pilot=P5_PIN,at=now())
    once(OUT/'lock.json',lock)
    (OUT/'blind').mkdir()
    q=dict(status='running',start=now(),pid=os.getpid(),manifest=digest,parallelism=LIMIT,
           tracks={t:dict(status='waiting',message='Pending Phase 5.') for t in SEEDS},
           jobs={k:dict(track=t,seed=SEEDS[t],total=BUDGETS[t],status='waiting') for k,t in slots.items()})
    try:
        run(q,lock)
        q.update(status='failed' if any(r['status']=='failed' for r in q['tracks'].values()) else 'done',ended=now())
        once(OUT/'results.json',q)
    except Exception:
        q.update(status='failed',error=traceback.format_exc(),ended=now())
        raise
    finally:publish(q)
if __name__=='__main__':main()
