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
OUT, LOG, CK = (ROOT / section / 'p67confirm' for section in ('results', 'logs', 'checkpoints'))
SEEDS = {'Rapid': 710002}
BUDGETS = dict.fromkeys(SEEDS, 10_000_000)
COUNTS = ('walking', 'maintained', 'tracking', 'joint', 'symptom_n', 'unscored')
DIGESTS = ('common_rollout', 'initial', 'first_rollout')
LIMIT = 3


sys.path.insert(0,str(HERE))
import secrets
import speed_task
PREV=ROOT/'results/p5adapt'
P5=ROOT/'results/p5extend'
P5_CODE=ROOT/'training/p5extend'
PAIR=ROOT/'results/p5pair'
PAIR_CODE=ROOT/'training/p5pair'
PAIR_PIN='efe401d10ce5261c7dc6d81eef2858715ee7bde3d034ff20d2a41f99c1d051be'
PAIR_RESULTS='637dfbf7eeaed045c781c8c4d4226662767cafc9acd41ee1ab0886e9dd3e0d76'
FOCUS=ROOT/'results/p5focus'
FOCUS_CODE=ROOT/'training/p5focus'
FOCUS_PIN='123f2ce098e25d54cde05e17009b3ecdee7a00a5357ed029c338ff11d6a05c3d'
FOCUS_RESULTS='0179b1415e58147972617fa477546172474060a98088bc4535273575925bae54'
ARCHIVE=ROOT/'results/p5ab'
ARCHIVE_CODE=ROOT/'training/p5ab'
FLIGHT=ROOT/'results/p67ab'
P5_PIN='7868cb3801dd5ea0f601d16e3fcf3e1938859f459db57476b6f6bcc52cd31d39'
CONFIRM_PIN=json.loads((HERE/'pilot.json').read_bytes())['manifest']
CONFIRM=ROOT/'results/p5confirm'
AB_PIN='bc0b4198f641547aced8eaf5e830a25ab33b0f1531f6e91f7a8ef56fdb491e24'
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
    if not __debug__ or HERE != ROOT / 'training/p67confirm' or Path(sys.prefix).resolve() != ROOT / '.venv':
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

PROBES = ('Control', 'Variant')
PARENT = {'Rapid': 'Rapid-A', 'Toe': 'Toe-B'}
REVIEW = {'Rapid': ('R0', 'R3'), 'Toe': ('T0', 'T1')}


def archives(pilot):
    assert pilot['manifest'] == P5_PIN
    for code, pin, prior, results in (
        (FOCUS_CODE, FOCUS_PIN, ARCHIVE_CODE, ARCHIVE),
        (ARCHIVE_CODE, AB_PIN, ROOT/'training/p5adapt', PREV)
    ):
        manifest = code/'manifest.json'
        assert sha(manifest) == pin
        digests = read(manifest)
        for name in ('source-lock.json', 'resume.json'):
            assert sha(code/name) == digests[name], name
        for name, digest in read(code/'source-lock.json').items():
            path = (prior if name == 'manifest.json' else results)/name
            assert sha(path) == digest, name
    for code, pin in ((P5_CODE, P5_PIN), (PAIR_CODE, PAIR_PIN)):
        assert sha(code/'manifest.json') == pin
        for name,digest in read(code/'manifest.json').items():
            assert sha(code/name) == digest, name
        for name,digest in read(code/'source-lock.json').items():
            assert sha(ROOT/name) == digest, name
    assert pilot['baseline_sha256'] == sha(PAIR/'results.json') == PAIR_RESULTS
    pair = read(PAIR/'results.json')
    assert pair['manifest'] == PAIR_PIN and pair['status'] == 'done'
    assert pair['baseline_sha256'] == sha(FOCUS/'results.json') == FOCUS_RESULTS
    focus = read(FOCUS/'results.json')
    assert focus['manifest'] == FOCUS_PIN and focus['status'] == 'done'
    assert focus['baseline_sha256'] == sha(ARCHIVE/'results.json')
    previous = read(ARCHIVE/'results.json')
    old = read(PREV/'results.json')
    assert previous['manifest'] == AB_PIN and previous['status'] == old['status'] == 'done'
    assert previous['baseline_sha256'] == sha(PREV/'baseline/summary.json')
    assert old['manifest'] == sha(ROOT/'training/p5adapt/manifest.json')
    return previous, old


def start_point(t):
    src = read(PAIR_CODE/'resume.json')[t]
    assert src == read(FOCUS_CODE/'resume.json')[t]
    key = PARENT[t]
    prior = read(ARCHIVE_CODE/'resume.json')[t]
    assert prior['weights'] == read(PREV/(t+'-Respond')/'checkpoints.json')[-1]['weights']
    previous = read(ARCHIVE/key/'config.json')
    assert previous['source'] == prior and previous['seed'] == SEEDS[t]
    ck = read(ARCHIVE/key/'checkpoints.json')[-1]
    assert src['seed'] == SEEDS[t] and src['steps'] == ck['steps'] == 2_000_000
    assert src['path'] == f'checkpoints/p5ab/{key}/step-2000000'
    for ext, name in (('.zip','model'), ('.pkl','norm')):
        assert sha((ROOT/src['path']).with_suffix(ext)) == ck[name] == src[name]
    assert ck['weights'] == src['weights']
    return src


def validate_fit(t, folder, cfg, state, src):
    assert cfg['source'] == src
    assert cfg['target_ramp_steps'] == 0 and cfg['support_at_full_strength'] is False
    assert cfg['lr'] == .000075 and cfg['envs'] == 128 and cfg['cpu'] is True
    assert cfg['epochs'] == 10 and cfg['batch_size'] == 256 and cfg['rollout'] == 50
    assert cfg['reset_base'] == {'Rapid':59_010_000, 'Toe':59_020_000}[t]
    assert cfg['steps'] == state['steps'] == 2_000_000 and state['iterations'] == 313
    assert state['initial'] == src['weights'] and state['adam_steps']-state['initial_adam'] == 78130
    assert state['initial_adam'] == 78130 * (src['cumulative_steps']//2_000_000)
    checkpoints=read(folder/'checkpoints.json')
    assert checkpoints[0]['weights'] == src['weights'] and checkpoints[-1]['steps'] == 2_000_000
    return checkpoints[-1]


def reference(t, src):
    key=t+'-Control'
    folder=FOCUS/key
    history=read(FOCUS/'results.json')
    ref=history['jobs'][key]
    cfg=read(folder/'config.json')
    state=read(folder/'state.json')
    assert ref['status']==state['status']=='done'
    assert ref['seed']==cfg['seed']==state['seed']==SEEDS[t]
    assert cfg['track']==t and cfg['stage']=='Control' and cfg['manifest']==FOCUS_PIN
    assert cfg['command_gain']==1. and cfg['slow_penalty_weight']==0.
    assert cfg['tracking_multiplier']==(1. if t=='Rapid' else 1.5)
    assert all(state[k]==ref[k] for k in (*DIGESTS,*COUNTS))
    ck=validate_fit(t,folder,cfg,state,src)
    endpoint=dict(ck,seed=SEEDS[t],path=f'checkpoints/p5focus/{key}/step-2000000')
    for ext,k in (('.zip','model'),('.pkl','norm')):
        assert sha((ROOT/endpoint['path']).with_suffix(ext)) == ck[k]
    return endpoint,ref


def original_probe(t, stage, j, src, endpoint, ref):
    key=t+'-'+stage
    folder=PAIR/key
    state=read(folder/'state.json')
    cfg=read(folder/'config.json')
    first={'Rapid':60_010_000,'Toe':60_020_000}[t]
    expected=list(range(first,first+20))
    assert cfg['run']=='p5pair' and cfg['manifest']==PAIR_PIN
    assert cfg['track']==j['track']==t and cfg['stage']==j['stage']==stage
    assert j['seed']==cfg['seed']==state['seed']==SEEDS[t] and cfg['eval_starts']==expected
    assert cfg['tracking_multiplier']==(1. if t=='Rapid' else 1.5)
    assert cfg['command_gain']==(2. if key=='Toe-Variant' else 1.)
    train=key=='Rapid-Variant'
    assert cfg['speed_penalty_weight']==(2. if train else 0.)
    assert state['status']=='done' and state['steps']==j['steps']==cfg['steps']==j['total']==(2_000_000 if train else 0)
    assert all(state[n]==j[n] for n in (*COUNTS,*DIGESTS))
    if train:
        validate_fit(t,folder,cfg,state,src)
    else:
        assert cfg['source']==endpoint
        assert all(j[n]==ref[n] for n in DIGESTS)
    score = read(folder/'score.json')
    assert score['track'] == t and score['commands'] is True and score['starts'] == expected
    assert all(score[n] == j[n] for n in COUNTS)
    assert score['trace_sha256'] == sha(folder/'trajectories.npz')
    rows = score['rows']
    assert [r['start'] for r in rows] == expected
    assert [r['order'] for r in rows] == [0,1]*10
    assert all(r['joint'] == (r['gait'] and r['symptom'] is False and r['meets_speed']) for r in rows)
    assert j['joint'] == sum(r['joint'] for r in rows)
    return [(r['start'], r['initial_hash'], r['order']) for r in rows]



def continuation_sources(t):
    # Reconstruct the shared prefix from the two earlier experiments. Rapid
    # branches before this continuation. Toe still has one common policy.
    history = read(PAIR/'results.json')
    src = start_point(t)
    endpoint, ref = reference(t, src)
    rows = [history['jobs'][t+'-'+k] for k in PROBES]
    panels = [original_probe(t, k, j, src, endpoint, ref) for k,j in zip(PROBES,rows)]
    assert panels[0] == panels[1]
    assert all(j['initial'] == src['weights'] for j in rows)
    assert all(rows[0][k] == rows[1][k] for k in DIGESTS)
    sources = {}
    for stage in PROBES:
        key = t+'-'+stage
        if key == 'Rapid-Variant':
            ck = read(PAIR/key/'checkpoints.json')[-1]
            origin = dict(ck, seed=SEEDS[t], path=f'checkpoints/p5pair/{key}/step-2000000')
        else:
            origin = endpoint
        expected = dict(origin, cumulative_steps=src['cumulative_steps']+2_000_000)
        assert read(P5_CODE/'resume.json')[key] == expected
        assert expected['cumulative_steps'] == (18_000_000 if t == 'Rapid' else 14_000_000)
        for ext, field in (('.zip','model'), ('.pkl','norm')):
            assert sha((ROOT/expected['path']).with_suffix(ext)) == expected[field]
        sources[stage] = expected
    if t == 'Toe':
        assert sources['Control'] == sources['Variant']
    return sources


def check_extension(t, stage, job, source):
    from evaluate5 import rescore
    import numpy as np
    key = t+'-'+stage
    folder = P5/key
    cfg = read(folder/'config.json')
    state = read(folder/'state.json')
    first = {'Rapid':62_010_000, 'Toe':62_020_000}[t]
    expected = list(range(first, first+20))
    assert cfg['run'] == 'p5extend' and cfg['manifest'] == P5_PIN and cfg['source'] == source
    assert cfg['track'] == job['track'] == t and cfg['stage'] == job['stage'] == stage
    assert cfg['seed'] == state['seed'] == job['seed'] == SEEDS[t] and cfg['eval_starts'] == expected
    assert cfg['reset_base'] == state['reset_base'] == {'Rapid':63_010_000, 'Toe':63_020_000}[t]
    assert cfg['lr'] == .000075 and cfg['envs'] == 128 and cfg['cpu'] is True and cfg['workers'] == 4
    assert cfg['epochs'] == 10 and cfg['batch_size'] == 256 and cfg['rollout'] == 50
    assert cfg['last_of_each_2M'] == 25 and cfg['restart_at'] is None
    assert cfg['target_ramp_steps'] == 0 and cfg['support_at_full_strength'] is False
    assert cfg['edit'] == dict(speed_weight=1., motion_weight=0.)
    assert cfg['command_gain'] == 1. and cfg['eval_command_gain'] == (2. if key=='Toe-Variant' else 1.)
    assert cfg['tracking_multiplier'] == (1. if t=='Rapid' else 1.5)
    assert cfg['speed_penalty_weight'] == (2. if key=='Rapid-Variant' else 0.)
    assert state['status'] == 'done' and state['steps'] == job['steps'] == job['total'] == cfg['steps'] == 6_000_000
    assert state['initial'] == source['weights'] and state['iterations'] == 939
    assert state['initial_adam'] == 78130 * (source['cumulative_steps']//2_000_000)
    assert state['adam_steps'] - state['initial_adam'] == 234390
    assert all(state[n] == job[n] for n in (*COUNTS,*DIGESTS))

    ckpts = read(folder/'checkpoints.json')
    assert [ck['steps'] for ck in ckpts] == cfg['save_steps'] == [0,2_000_000,4_000_000,6_000_000]
    assert ckpts[0]['weights'] == source['weights']
    assert [r['steps'] for r in state['evaluations']] == cfg['save_steps'][1:]
    for ck in ckpts:
        path = ROOT/'checkpoints/p5extend'/key/('step-'+str(ck['steps']))
        for ext, field in (('.zip','model'), ('.pkl','norm')):
            assert sha(path.with_suffix(ext)) == ck[field]
    starts, replica, assessments = [], [], {}
    for ck, saved in zip(ckpts[1:], state['evaluations']):
        step = ck['steps']
        case = folder if step == 6_000_000 else folder/f'eval-{step}'
        summary = read(case/'summary.json')
        assert summary['checkpoint'] == ck and summary['independently_rescored'] is True
        assert summary['steps'] == step and summary['seed'] == SEEDS[t]
        assert summary['track'] == t and summary['stage'] == stage
        assert all(summary[n] == cfg[n] for n in ('command_gain', 'eval_command_gain'))
        assert all(summary[n] == saved[n] for n in ('steps', 'walking', 'maintained', 'tracking', 'joint', 'mae_m_s', 'response_m_s'))
        score = read(case/'score.json')
        assert sha(case/'trajectories.npz') == summary['trace_sha256'] == score['trace_sha256']
        assert score == json.loads(json.dumps(rescore(case), allow_nan=False))
        assert score['track'] == t and score['commands'] is True and score['starts'] == expected
        assert all(score[n] == summary[n] for n in (*COUNTS,'mae_m_s','response_m_s'))
        if step == 6_000_000:
            assert all(score[n] == job[n] for n in COUNTS)
        rows = score['rows']
        assert [r['start'] for r in rows] == expected and [r['order'] for r in rows] == [0,1]*10
        assert all(r['joint'] == (r['gait'] and r['symptom'] is False and r['meets_speed']) for r in rows)
        assert score['joint'] == sum(r['joint'] for r in rows)
        starts.append([(r['start'],r['initial_hash'],r['order']) for r in rows])
        neutral = sha256()
        with np.load(case/'trajectories.npz',allow_pickle=False) as trace:
            for start in expected:
                for prefix in ('a','c','x'):
                    neutral.update(trace[prefix+str(start)][:250].tobytes())
        assert neutral.hexdigest() == summary['neutral_sha256']
        replica.append((ck['weights'], summary['norm_stats_sha256'], neutral.hexdigest()))
        assessments[str(step)] = sha(case/'score.json')
    assert starts[0] == starts[1] == starts[2]
    return dict(starts=starts, replica=replica, assessments=assessments)


def original_gate(pilot, t):
    arms = [pilot['jobs'][t+'-'+k] for k in PROBES]
    if any(j['status'] == 'failed' for j in arms):
        return dict(eligible=False, reason='Training failure')
    if not all(j['status'] == 'done' for j in arms):
        if pilot['status'] in ('failed', 'review', 'done'):
            return dict(eligible=False, reason='Incomplete Phase 5 comparison')
        return None
    previous, old = archives(pilot)
    sources = continuation_sources(t)
    checks_by_arm = [check_extension(t, k, j, sources[k]) for k,j in zip(PROBES,arms)]
    review = read(HERE/'review.json')
    for key in REVIEW[t]:
        assert sha(PREV/'baseline'/key/'trajectories.npz') == review['trajectory_hashes'][key]
    a, b = arms
    archive = old['cases'][t]
    prior = previous['cases'][t]
    feedback = PREV/(t+'-Preserve')/'score.json'
    assert read(feedback)['trace_sha256'] == sha(feedback.with_name('trajectories.npz'))
    paired = checks_by_arm[0]['starts'] == checks_by_arm[1]['starts']
    if t == 'Toe':
        paired = (paired and all(a[k] == b[k] for k in DIGESTS)
                  and checks_by_arm[0]['replica'] == checks_by_arm[1]['replica'])
    pair_history = read(PAIR/'results.json')['cases'][t]
    historical=read(FOCUS/'results.json')['cases'][t]
    checks = dict(archive=pair_history['baseline'] and pair_history['paired'] and historical['baseline'] and historical['paired'] and pilot['baseline'][t] and archive['baseline'] and archive['paired']
                          and prior['baseline'] and prior['paired'],
                  review=review['cases'][t]['passed'], preserve=archive['preserve'],
                  parity=paired, respond=max(a['joint'],b['joint']) >= 16)
    if t in pilot.get('cases', {}):
        verdict = pilot['cases'][t]
        assert verdict['paired'] == paired and verdict['baseline'] == pilot['baseline'][t]
        assert all(verdict[k] == (j['joint'] >= 16) for k,j in zip(PROBES,arms))
        assert verdict['passed'] == (paired and pilot['baseline'][t] and checks['respond'])
    return dict(eligible=all(checks.values()), checks=checks,
                reason=', '.join(k for k,v in checks.items() if not v),
                passed_arms=[k for k,j in zip(PROBES,arms) if j['joint'] >= 16],
                feedback_sha256=sha(feedback), pilot=P5_PIN,
                assessment_steps=6_000_000,
                assessments={k:d['assessments'] for k,d in zip(PROBES,checks_by_arm)},
                probes={k:sha(P5/(t+'-'+k)/'score.json') for k in PROBES})


def gate(pilot,t):
    """Recompute the earlier hold and the separate, single-gain confirmation."""
    from evaluate5 import rescore
    assert t=='Rapid'
    old_path=ROOT/'results/p67extend/Rapid.gate.json'
    assert sha(old_path)=='912ece54db8ad066689985d52a159a909a2891970db503c3f969a04ce64f4c6c'
    old=read(old_path)
    assert original_gate(pilot,t)==old and not old['eligible'] and old['reason']=='respond'
    assert pilot['status']=='done' and read(ROOT/'results/p67extend/results.json')['status']=='done'
    assert old['checks']==dict(archive=True,review=True,preserve=True,parity=True,respond=False)
    r=read(CONFIRM/'results.json')
    lock=read(CONFIRM/'lock.json')
    assert r['status']=='done' and r['track']==t and r['source_manifest']==P5_PIN
    assert r['gain_manifest']=='8ddcd96e86fe0b3396af384537d9ba7027d61c99b8a8f34c12d88f1e855ae148'
    for code,pin in [(ROOT/'training/p5gain',r['gain_manifest']), (ROOT/'training/p5confirm',CONFIRM_PIN)]:
        assert sha(code/'manifest.json')==pin
        for f,h in read(code/'manifest.json').items():
            assert sha(code/f)==h
    assert r['parent_gate_sha256']==sha(old_path)
    assert sha(ROOT/'results/p5gain/results.json')=='66e836e54b7b5f9848952f72924f625d35df632aa740af3b0528d0359ef20c02'
    assert r['checkpoint']==read(P5/'Rapid-Variant/summary.json')['checkpoint']
    assert r['checkpoint']['model']==read(ROOT/'results/p5gain/results.json')['model']
    assert r['manifest']==lock['manifest']==CONFIRM_PIN
    assert r['seed']==lock['seed']==SEEDS[t] and r['gain']==lock['gain']==1.25
    assert r['threshold']==lock['threshold']==16
    assert r['starts']==lock['starts']==list(range(64010000,64010020))
    assert r['checks'] and all(v is True for v in r['checks'].values())
    score=read(CONFIRM/'score.json')
    assert r['score_sha256']==sha(CONFIRM/'score.json')
    assert r['trace_sha256']==score['trace_sha256']==sha(CONFIRM/'trajectories.npz')
    assert r['windows_sha256']==sha(CONFIRM/'windows.json')
    assert score==json.loads(json.dumps(rescore(CONFIRM),allow_nan=False))
    assert score['commands'] is True and score['track']==t and score['starts']==r['starts']
    assert all(score[k]==r[k] for k in (*COUNTS,'full','mae_m_s','response_m_s','orders','falls'))
    rows=score['rows']
    assert [v['order'] for v in rows]==[0,1]*10 and [v['start'] for v in rows]==r['starts']
    hashes={v['initial_hash'] for v in rows}
    assert len(hashes)==20
    for previous in (P5/'Rapid-Variant', P5/'Rapid-Control', PREV/'Rapid-Preserve'):
        assert not hashes.intersection(v['initial_hash'] for v in read(previous/'score.json')['rows'])
    for v in rows:
        assert v['joint']==bool(v['gait'] and v['symptom'] is False and
                                v['mae_m_s']<=.15 and v['response_m_s']>=.15)
    assert r['joint']==sum(v['joint'] for v in rows) and r['passed']==(r['joint']>=16)
    checks=dict(old['checks'],respond=r['passed'])
    return dict(eligible=all(checks.values()),checks=checks,
                reason=', '.join(k for k,v in checks.items() if not v),
                feedback_sha256=old['feedback_sha256'],pilot=CONFIRM_PIN,source_pilot=P5_PIN,
                source_gate_sha256=sha(old_path),confirmation_sha256=sha(CONFIRM/'results.json'),
                score_sha256=r['score_sha256'],trace_sha256=r['trace_sha256'],
                phase5_gain=1.25,phase6_gain=1.,joint=r['joint'],threshold=16)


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

def available_slots(pilot, original):
    # Earlier queues can spawn queued fits between our reads. Reserve those
    # fits too, bounded by their respective worker limits.
    def reserved(queue):
        outstanding = sum(j['status'] in ('running','waiting') for j in queue['jobs'].values())
        return min(queue['parallelism'], outstanding)
    return max(0, LIMIT - reserved(pilot) - reserved(original))


def run(q,lock):
    active={}
    while True:
        pilot=read(P5/'results.json')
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
        capacity=available_slots(pilot, read(FLIGHT/'queue.json'))
        q['available_slots_after_reservations']=capacity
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
    pilot=read(P5/'results.json')
    archives(pilot)
    available_slots(pilot,read(FLIGHT/'queue.json'))
    for track in SEEDS:
        continuation_sources(track)
        for source in REVIEW[track]:
            assert sha(PREV/'baseline'/source/'trajectories.npz')==read(HERE/'review.json')['trajectory_hashes'][source]
    if sys.argv[1:]==['--check']:
        verdict=gate(pilot,'Rapid')
        print('Independent Rapid confirmation eligibility',verdict['eligible'],verdict['checks'])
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
    lock=dict(manifest=digest,slots=slots,assignments=assign,pilot=CONFIRM_PIN,at=now())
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
