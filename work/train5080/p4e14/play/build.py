"""Embed two matched Walker2d training histories and the existing project renderer in one offline page."""
from pathlib import Path
import argparse
import json
import math


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
OUT = HERE.parents[3]/'outputs/Train5080/Phase4E14/Replay.html'
ART = STUDY.parent/'p4e11/view/art.js'
SEED = 37401
PREVIEW_SEED = 406000
ARM_IDS = [f'flight{i}-{SEED}' for i in (0, 1)]


def require(x, message):
    if not x:
        raise ValueError(message)


def validate(clip, step):
    require(clip['steps']==step and clip['task']=='Walker2d-v5' and clip['fps']==25, 'Unexpected clip header')
    require(clip['seed'] == PREVIEW_SEED, 'Unexpected preview seed')
    frames = clip['frames']
    require(len(frames)==200, 'Expected 8 seconds of 25 Hz samples')
    ep=1
    for i,f in enumerate(frames):
        require(f['sample']==i*5, 'Frame alignment differs from 125 Hz source')
        require(f['episode'] in [ep,ep+1] and (i or f['episode']==1), 'Invalid episode reset')
        ep=f['episode']
        require(len(f['contact'])==2 and all(type(k) is bool for k in f['contact']), 'Expected two contact flags')
        require(len(f['legs'])==2 and all(len(leg)==4 for leg in f['legs']), 'Missing joints')
        points=[f['hip'],f['shoulder'],*f['legs'][0],*f['legs'][1]]
        require(all(len(p)==2 and all(math.isfinite(k) for k in p) for p in points), 'Invalid joint position')
        require(all(math.isfinite(f[k]) for k in ('speed','camera','tilt')), 'Invalid motion trace')
        for leg in f['legs']:
            for u,v,expected in zip([f['hip'],*leg],leg,[.45,.5,0,.2]):
                require(abs(math.dist(u,v)-expected) < .0001, 'Invalid segment length')
    # A reset can occur in the four source samples after the final displayed frame.
    require(clip['episodes'] in (ep, ep+1), 'Episode count mismatch')
    return frames


ARCHIVES = (STUDY/'archive/results/p4e14', STUDY.parent/'p4e13/archive/results/p4e13')
LEVELS = [2,4,6,8,10]


def read(path):
    return json.loads(path.read_bytes())


def load_clips(demo=False):
    steps = [2] if demo else LEVELS
    # A fixture can use only the two matched 2M snapshots archived in 4E.13.
    archives = (ARCHIVES[1], ARCHIVES[1]) if demo else ARCHIVES
    records = []
    configs = []
    for arm,(archive,key) in enumerate(zip(archives, ARM_IDS)):
        folder = archive/key
        if not demo:
            cfg = read(folder/'config.json')
            spec = read(archive.parents[1]/'training'/archive.name/'study.json')
            require(cfg['run']==archive.name and cfg['group']==f'flight{arm}' and cfg['seed']==SEED,
                    'Unexpected training configuration')
            require(cfg['reward_arm']==('cadence1','flight1')[arm], 'Unexpected reward')
            require(cfg['source']==f'p4e06/{key}' and cfg['checkpoint']==spec['checkpoints'][key],
                    'Unexpected model or normalizer')
            require(cfg['checkpoint']['steps']==2_000_000 and cfg['steps']==10_000_000 and
                    cfg['save']==[n*1_000_000 for n in steps], 'Expected continuation from 2M to 10M')
            configs.append(cfg)
        records.append([validate(read(folder/f'clip-{n}000000.json'),n*1_000_000) for n in steps])
    if not demo:
        for field in ['task','seed','rollout','last_of_each_2M','epochs','lr','policy','target_kl','envs',
                      'batch_size','mlp','gamma','gae_lambda','feature_stats','norm_obs','norm_rew','device','lock']:
            require(configs[0][field]==configs[1][field], 'Training configuration differs in '+field)
        require(read(ARCHIVES[1]/ARM_IDS[0]/'clip-2000000.json')['frames']==records[0][0],
                '2M control differs from the original reference')
    return records[0], records[1], steps


def build(demo=False):
    target = HERE/'demo.html' if demo else OUT
    baseline, repairs, steps = load_clips(demo)
    require(all(track[0]==baseline[0][0] for track in baseline+repairs), 'Preview starts do not match')
    require(baseline[0]!=repairs[0], 'The two 2M policies appear identical')
    payload = json.dumps([baseline,repairs],allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    panel = (HERE/'panel.html').read_text(encoding='utf-8')
    panels = []
    for index,title in enumerate(['Original reward','Added flight penalty']):
        panels.append(panel.replace('%ARM%',f'R{index}').replace('%TITLE%',title).replace('%ID%',str(index))
                      .replace('%INITIAL%',str(steps[-1])))
    markup = (HERE/'replay.html').read_text(encoding='utf-8')
    tag = '4E.06 · TEST FIXTURE' if demo else '4E.14'
    marks = ''.join(f'<button id="step{i}" aria-pressed="{str(n==steps[-1]).lower()}" aria-label="Both policies at {n} million steps">{n}M</button>' for i,n in enumerate(steps))
    if __package__:
        from .evaluations import build as assessment
    else:
        from evaluations import build as assessment
    evaluation = assessment((ARCHIVES[1],ARCHIVES[1]) if demo else ARCHIVES, steps)
    for key,val in dict(EVALUATIONS=evaluation, ART=ART.read_text(encoding='utf-8'), PANELS=''.join(panels), DATA=payload,
                        CODE=(HERE/'player.js').read_text(encoding='utf-8'), TAG=tag, MARKS=marks,
                        SEED=PREVIEW_SEED).items():
        require('%'+key+'%' in markup, 'Unused template field '+key)
        markup = markup.replace('%'+key+'%',str(val))
    require('src="http' not in markup and 'href="http' not in markup and 'fetch(' not in markup, 'Expected a self-contained page')
    target.parent.mkdir(exist_ok=True,parents=True)
    part = target.with_suffix('.part')
    part.write_text(markup,encoding='utf-8')
    part.replace(target)
    clips = 2 * len(steps)
    print(f'{target} · {target.stat().st_size:,} bytes · {clips} verified clips · {clips*200} frames')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='Test the archived Phase 4E.06 pair inside the play directory.')
    build(parser.parse_args().demo)
