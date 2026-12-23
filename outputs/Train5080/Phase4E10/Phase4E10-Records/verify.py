"""Collect completed 4E.10 files once, rescore locally, then publish the English tables."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import zipfile

import numpy as np

import report10

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / 'archive'
DEST = HERE / 'rebuilt'
SRC = ARCHIVE / 'training' / 'p4e10'
RUN = 'p4e10'
SEED = 47401
GROUPS = ('heel0', 'heel1')
KEYS = [f'{g}-{SEED}' for g in GROUPS]
STEPS = report10.DEVELOPMENT
RESUME = STEPS[0]
# Original 4E.9 +2M model and normalizer digests, pinned independently of study.json.
PARENTS = {
    'heel0': ('8d705a3ab5fc0172113ec9077306919cad5fa1c5b1ae8098a8723f8bb61346d3',
              '1e2d52936c89b95a0262eb760698831b103fcf53dcff0fd43d3150d058e2dd44'),
    'heel1': ('d3d0ab36f04ed92b829b4999e13b0c31f01fa3a539306887275a25da1ee08d47',
              '7b43534f1faebe13fa29aa5e9f22634f0603603d0f097877bb7e8819c93865d1'),
}
LOCK = 'aebcef0ffd6b4f13b8290ac6483762e1bc6ab574c4bae8f006bf035e583894b2'
LIMIT = 96 * 1024**2
MANIFEST = 'manifest.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_hashes():
    return {p.name: sha(p.read_bytes()) for p in SRC.iterdir()
            if p.suffix in ('.py', '.json') and not p.is_symlink()}


def evaluations():
    for split, (start, steps) in report10.SPLITS.items():
        for step in (0, *steps):
            for i in range(2 if step else 1):
                tag = f's{SEED}-{GROUPS[i]}-{step}S' + ('-hold' if split == 'held' else '')
                yield tag, i, step, list(range(start, start+20))


def expected():
    """Allow only study assets. No viewer cache or unrelated training runs."""
    files = {'requirements-lock.txt', f'logs/{RUN}/queue.log'}
    files.update(f'training/{RUN}/{name}' for name in source_hashes())
    files.update(f'results/{RUN}/{name}' for name in
                 ('queue.json', 'results.json', 'locked.json', 'started.txt'))
    for key in KEYS:
        files.add(f'logs/{RUN}/{key}.log')
        files.update(f'results/{RUN}/{key}/{name}' for name in
                     ('config.json','checkpoints.json','state.json','metrics.jsonl',
                      'summary.json','progress.log','previews.json'))
        files.update(f'checkpoints/{RUN}/{key}/step-{step}.{ext}'
                     for step in STEPS for ext in ('zip','pkl'))
    for tag, *_ in evaluations():
        files.update(f'results/{RUN}/diagnostics/{tag}.{ext}' for ext in ('json','scores.json','npz'))
    return files


def optional(name):
    return bool(re.fullmatch(
        r'results/p4e10/(?:heel[01]-47401/clip-\d{1,8}\.json|diagnostics/status\.json|[A-Za-z0-9_-]+\.json)',
        name))


def inventory(hashes):
    required = expected()
    require(isinstance(hashes, dict) and len(hashes) <= 512, 'Invalid manifest')
    require(required <= hashes.keys(), f'Missing files: {required - hashes.keys()}')
    require(len({n.casefold() for n in hashes}) == len(hashes), 'Duplicate paths')
    for name, digest in hashes.items():
        require(name in required or optional(name), f'Unapproved path {name}')
        require(re.fullmatch('[a-f0-9]{64}', digest), f'Invalid digest for {name}')


def same(a, b):
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys()==b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (float,np.floating)):
        return type(b) in (float,int) and math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-7)
    if isinstance(a, (bool,np.bool_)):
        return type(b) is bool and bool(a)==b
    return a==b


def rescore(path, meta, saved):
    import detector, measures, heel
    starts = meta['starts']
    files = {k+str(s)+'.npy' for s in starts for k in 'fpvar'}
    with zipfile.ZipFile(path) as z:
        require(len(z.namelist())==len(files) and set(z.namelist())==files, path.name+' arrays')
        require(all(i.file_size<=200000 for i in z.infolist()), path.name+' array size')
    raw = detector.score(meta, path)
    require(len(raw)==len(saved)==20 and [x['start'] for x in raw]==starts, path.name+' starts')
    with np.load(path,allow_pickle=False) as z:
        for row,score in zip(raw,saved):
            k = str(row['start'])
            n = row['steps']
            require(1<=n<=1000 and row['full']==(row['truncated'] and not row['terminated']),
                    f'Invalid length for {path.name} start {k}')
            arrays = {name:z[name+k] for name in 'fpvar'}
            for name,shape in dict(f=(4*n,5),p=(n+1,9),v=(n+1,9),a=(n,6),r=(n,)).items():
                arr = arrays[name]
                require(arr.shape==shape and arr.dtype==np.float32 and np.isfinite(arr).all(),
                        f'Invalid {name} in {path.name} start {k}')
            measures.inspect_walk(row,arrays['p'],arrays['f'],'cadence')
            heel.inspect(row,arrays['p'],arrays['f'])
            if not same(row,score):
                keys = [key for key in row.keys() | score.keys()
                        if key not in row or key not in score or not same(row[key],score[key])]
                raise ValueError(f'Score mismatch for {path.name} start {k}: {keys}')
    print(f'{path.stem} · 20 trajectories verified',flush=True)


def verify_metrics(rows, key):
    """Expect four additional blocks, each with 312 full rollouts and one half rollout."""
    points = [RESUME]
    for previous, end in zip(STEPS, STEPS[1:]):
        points.extend(range(previous+6400, end, 6400))
        points.append(end)
    require(len(rows)==1253 and [r['steps'] for r in rows]==points, f'Missing updates {key}')
    adam = 78130
    for i, (step, row) in enumerate(zip(points,rows)):
        updates = 0 if i==0 else 130 if step % 2000000==0 else 250
        adam += updates
        require(row['iterations']==313+i and row['adam_steps']==adam and
                row['used_minibatches']==row['planned_minibatches']==updates
                and not row['short_update'] and row['epochs_entered']==10*(313+i),
                f'Optimizer history mismatch {key} +{step}')
    require(adam==390650, f'Incorrect optimizer total {key}')


def verify(root):
    require(__debug__, 'Run Python without -O so detector assertions remain active')
    require(root.is_dir() and not root.is_symlink(), 'Missing or linked archive')
    paths = list(root.rglob('*'))
    require(not any(p.is_symlink() for p in paths), 'Archive contains links')
    hashes = load(root/MANIFEST)
    inventory(hashes)
    require({p.relative_to(root).as_posix() for p in paths if p.is_file()}==set(hashes)|{MANIFEST},
            'Unrecorded or missing local file')
    for name,digest in hashes.items():
        path = root/name
        require(path.stat().st_nlink==1 and sha(path.read_bytes())==digest, f'Local digest mismatch {name}')
    d = root/'results'/RUN
    queue = load(d/'queue.json')
    require(queue['status']=='done' and queue['completed']==queue['maximum']==4 and queue['keys']==KEYS,
            'Incomplete or mismatched run')
    results = load(d/'results.json')
    require([r['steps'] for r in results['history']]==[0,*STEPS] and
            set(results['heldout'])=={'source','resume0','resume1','R0','R1'}, 'Incomplete evaluations')
    development = {r['steps']:r for r in results['history']}
    require(hashes['requirements-lock.txt']==LOCK, 'Requirements changed')
    lock = load(d/'locked.json')['files']
    require(lock==source_hashes(), 'Training code differs from the local sources')
    for name,digest in lock.items():
        require(hashes[f'training/{RUN}/{name}']==digest, f'Code changed for {name}')
    study = load(SRC/'study.json')
    require(study['seed']==SEED and study['study']==RUN and study['checkpoint']['steps']==8000000
            and study['steps']==STEPS[-1] and study['levels']==list(STEPS[1:])
            and study['source']=='p4e07/cadence1-47401' and set(study['resume'])==set(GROUPS),
            'Source protocol mismatch')
    require(lock['reference.py']==study['reward_sha'], 'Source reward changed')
    checkpoints = {}
    expected_config = dict(run=RUN,task='Walker2d-v5',seed=SEED,envs=128,device='cpu',batch_size=256,
                           workers=4,epochs=10,lr=.000075,rollout=50,last_of_each_2M=25,
                           steps=STEPS[-1],save=list(STEPS),target_kl=None,norm_obs=True,norm_rew=True)
    common = None
    initials = set()
    for i,key in enumerate(KEYS):
        arm = d/key
        resume = study['resume'][GROUPS[i]]
        model, norm = PARENTS[GROUPS[i]]
        require(resume['source']=='p4e09/'+key and
                resume['checkpoint']==dict(steps=RESUME,model=model,norm=norm),
                f'Incorrect 4E.9 parent for {key}')
        cfg = load(arm/'config.json')
        state = load(arm/'state.json')
        summary = load(arm/'summary.json')
        require(all(cfg[k]==v for k,v in expected_config.items()) and cfg['reward_arm']==GROUPS[i],
                f'Training conditions changed for {key}')
        controls = {k:v for k,v in cfg.items() if k not in ('group','reward_arm','start','source','checkpoint')}
        if i==0:
            common = controls
        require(controls==common and summary['initial']==state['initial'] and
                re.fullmatch('[0-9a-f]{64}',summary['initial']), 'Inconsistent conditions or policy identity')
        initials.add(summary['initial'])
        require(cfg['files']==lock and cfg['lock']==LOCK and cfg['seed']==SEED and cfg['group']==GROUPS[i]
                and cfg['source']==resume['source'] and cfg['checkpoint']==resume['checkpoint'] and cfg['lr']==study['lr'],
                f'Configuration mismatch {key}')
        require(state['status']=='done' and state['iterations']==1565 and summary['reloaded']
                and summary['updates']==15650 and
                summary['metrics']['action_check'] and state['steps']==summary['steps']==cfg['steps']==STEPS[-1]
                and state['adam_steps']==summary['adam_steps']==390650,
                f'Unfinished arm {key}')
        metrics = [json.loads(line) for line in (arm/'metrics.jsonl').read_bytes().splitlines()]
        verify_metrics(metrics,key)
        require(summary['first_rollout']==state['first_rollout']==metrics[1]['rollout_hash'],
                f'First rollout hash mismatch {key}')
        previews = [x['steps'] for x in load(arm/'previews.json')]
        require(previews==state['clips']==cfg['clips'], f'Preview list mismatch {key}')
        for n in previews:
            require(load(arm/f'clip-{n}.json')['steps']==n, f'Preview mismatch {key} +{n}')
        ck = load(arm/'checkpoints.json')
        require([r['steps'] for r in ck]==list(STEPS) and ck==state['checkpoints'], f'Checkpoint list {key}')
        for r in ck:
            step = r['steps']
            for label,ext in [('model','zip'),('norm','pkl')]:
                require(hashes[f'checkpoints/{RUN}/{key}/step-{step}.{ext}']==r[label],
                        f'Checkpoint hash mismatch {key} +{step}')
                if step==RESUME:
                    require(r[label]==resume['checkpoint'][label], f'Incorrect starting checkpoint for {key}')
            checkpoints[i,step] = r
    require(len(initials)==2, 'Expected different policy states from the two 4E.9 checkpoints')
    sys.path.insert(0,str(SRC))
    import detector, measures, heel, protocol
    detector.selftest()
    measures.selftest()
    heel.selftest()
    for tag,i,step,starts in evaluations():
        path = d/'diagnostics'/f'{tag}.npz'
        meta = load(path.with_suffix('.json'))
        scores = load(path.with_suffix('.scores.json'))
        require(meta['label']==scores['label']==tag and meta['group']==GROUPS[i] and
                meta['train_seed']==SEED and meta['steps']==step and meta['starts']==starts, f'Wrong trial set {tag}')
        reference = study['checkpoint'] if step==0 else checkpoints[i,step]
        require(meta['checkpoint']==reference and meta['sha256']==sha(path.read_bytes()),
                f'Unlinked diagnostic {tag}')
        rescore(path,meta,scores['episodes'])
        if tag.endswith('-hold'):
            label = 'source' if not step else ('resume' if step==RESUME else 'R')+str(i)
            published = results['heldout'][label]
        else:
            published = development[step]['R'+str(i)]
        require(same(protocol.label(scores['episodes'],step),published), f'Published scores mismatch {tag}')
    print(f'Verified {len(hashes)} files, {len(checkpoints)} checkpoints and {20*report10.N_SETS} evaluations.', flush=True)



if __name__=='__main__':
    sys.dont_write_bytecode=True
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        expected_digest,name=line.split('  ',1)
        file=(HERE/name).resolve()
        require(file.is_relative_to(HERE) and sha(file.read_bytes())==expected_digest,name)
    verify(ARCHIVE)
    report10.build(ARCHIVE/'results'/RUN,DEST)
    import secondary10
    secondary10.build(ARCHIVE/'results'/RUN,DEST)
    for path in (HERE/'report').iterdir():
        if path.suffix not in ('.csv','.md'): continue
        require((DEST/path.name).read_bytes()==path.read_bytes(), 'Rebuilt file differs from '+path.name)
    print('Rebuilt tables and report in',DEST)
