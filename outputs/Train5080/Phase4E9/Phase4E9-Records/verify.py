"""Collect completed 4E.9 files once, rescore locally, then publish the English tables."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

import report9

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / 'archive'
DEST = HERE / 'rebuilt'
SRC = ARCHIVE / 'training' / 'p4e09'
RUN = 'p4e09'
SEED = 47401
GROUPS = ('heel0', 'heel1')
KEYS = [f'{g}-{SEED}' for g in GROUPS]
STEPS = (0, *report9.DEVELOPMENT)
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
    for split, (start, steps) in report9.SPLITS.items():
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
        r'results/p4e09/(?:heel[01]-47401/clip-\d{1,7}\.json|diagnostics/status\.json|[A-Za-z0-9_-]+\.json)',
        name))


def inventory(hashes):
    required = expected()
    require(isinstance(hashes, dict) and len(hashes) <= 512, 'Invalid manifest')
    require(required <= hashes.keys(), f'Missing files: {required - hashes.keys()}')
    require(len({n.casefold() for n in hashes}) == len(hashes), 'Duplicate paths')
    for name, digest in hashes.items():
        require(name in required or optional(name), f'Unapproved path {name}')
        require(re.fullmatch('[a-f0-9]{64}', digest), f'Invalid digest for {name}')


def stage(blob, root):
    """Write only validated members of the transport ZIP into an empty staging directory."""
    require(not root.is_symlink() and not any(root.iterdir()), 'Staging area must be empty')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        require(len(names)==len(set(names)) and len(names)<=513, 'Duplicate or excessive ZIP members')
        require(sum(i.file_size for i in z.infolist())<=LIMIT+131072 and
                z.getinfo(MANIFEST).file_size<=131072, 'Oversized ZIP')
        hashes = json.loads(z.read(MANIFEST))
        inventory(hashes)
        require(set(names)==set(hashes)|{MANIFEST}, 'ZIP inventory differs from manifest')
        for name in names:
            require(z.getinfo(name).file_size<=12*1024**2, f'Oversize {name}')
            data = z.read(name)
            if name != MANIFEST:
                require(sha(data)==hashes[name], f'Transfer digest mismatch for {name}')
            target = root/name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(data)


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
    require(hashes['requirements-lock.txt']==LOCK, 'Requirements changed')
    lock = load(d/'locked.json')['files']
    require(lock==source_hashes(), 'Training code differs from the local sources')
    for name,digest in lock.items():
        require(hashes[f'training/{RUN}/{name}']==digest, f'Code changed for {name}')
    study = load(SRC/'study.json')
    require(study['seed']==SEED and study['study']==RUN and study['checkpoint']['steps']==8000000
            and study['levels']==list(STEPS[1:]) and study['source']=='p4e07/cadence1-47401',
            'Source protocol mismatch')
    require(lock['reference.py']==study['reward_sha'], 'Source reward changed')
    checkpoints = {}
    expected_config = dict(run=RUN,task='Walker2d-v5',seed=SEED,envs=128,device='cpu',batch_size=256,
                           epochs=10,lr=.000075,rollout=50,steps=STEPS[-1],save=list(STEPS))
    common = None
    initial = None
    for i,key in enumerate(KEYS):
        arm = d/key
        cfg = load(arm/'config.json')
        state = load(arm/'state.json')
        summary = load(arm/'summary.json')
        require(all(cfg[k]==v for k,v in expected_config.items()) and cfg['reward_arm']==GROUPS[i],
                f'Training conditions changed for {key}')
        controls = {k:v for k,v in cfg.items() if k not in ('group','reward_arm','start')}
        if i==0:
            common, initial = controls, summary['initial']
        require(controls==common and summary['initial']==initial==state['initial'],
                'Paired conditions or starting policy differ')
        require(cfg['files']==lock and cfg['lock']==LOCK and cfg['seed']==SEED and cfg['group']==GROUPS[i]
                and cfg['source']==study['source'] and cfg['checkpoint']==study['checkpoint'] and cfg['lr']==study['lr'],
                f'Configuration mismatch {key}')
        require(state['status']=='done' and state['iterations']==313 and summary['reloaded'] and
                state['steps']==summary['steps']==cfg['steps']==STEPS[-1] and summary['adam_steps']==78130,
                f'Unfinished arm {key}')
        metrics = [json.loads(line) for line in (arm/'metrics.jsonl').read_bytes().splitlines()]
        require([x['steps'] for x in metrics]==[*range(0,STEPS[-1],6400),STEPS[-1]], f'Missing updates {key}')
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
                if step==0:
                    require(r[label]==study['checkpoint'][label], f'Incorrect starting checkpoint for {key}')
            checkpoints[i,step] = r
    sys.path.insert(0,str(SRC))
    import detector, measures, heel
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
    print(f'Verified {len(hashes)} files, 10 checkpoints and 240 evaluations.', flush=True)



if __name__=='__main__':
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        expected_digest,name=line.split('  ',1)
        file=(HERE/name).resolve()
        require(file.is_relative_to(HERE) and sha(file.read_bytes())==expected_digest,name)
    verify(ARCHIVE)
    report9.build(ARCHIVE/'results'/RUN,DEST)
    print('Rebuilt tables and report in',DEST)
