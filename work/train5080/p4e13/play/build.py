"""Embed one fixed Walker2d baseline, its repair checkpoints and the existing project renderer in one offline page."""
from pathlib import Path
import argparse
import json
import math
import gzip

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
OUT = HERE.parents[3]/'outputs/Train5080/Phase4E13/Replay.html'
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


def load_clips(demo):
    if demo:
        cache = OUT.parents[1]/'Phase4E6/Viewer/cache-p4e06'
        pair = []
        for arm in range(2):
            with gzip.open(cache/f'3-{arm}-2000000.gz') as f:
                record = json.load(f)
            require(record['pair']==3 and record['arm']==arm, 'Unexpected fixture')
            pair.append(validate(record['clip'], 2_000_000))
        return pair[0], [pair[1]], [2]

    base = STUDY/'archive/results/p4e13'
    r0, r1 = (base/key for key in ARM_IDS)
    cfg = json.loads((r1/'config.json').read_bytes())
    require(cfg['run']=='p4e13' and cfg['group']=='flight1' and cfg['seed']==SEED,
            'Unexpected training configuration')
    spec = json.loads((STUDY/'src/study.json').read_bytes())
    require(cfg['source']=='p4e06/flight1-37401' and cfg['checkpoint']==spec['checkpoints'][ARM_IDS[1]],
            'Unexpected model or normalizer')
    require(cfg['checkpoint']['steps']==2_000_000 and cfg['steps']==10_000_000,
            'Expected continuation from 2M to 10M')

    def read(folder, count):
        step = count * 1_000_000
        return validate(json.loads((folder/f'clip-{step}.json').read_bytes()), step)

    steps = [2, 4, 6, 8, 10]
    return read(r0, 2), [read(r1, count) for count in steps], steps


def build(demo=False):
    target = HERE/'demo.html' if demo else OUT
    baseline, repairs, steps = load_clips(demo)
    require(all(track[0]==baseline[0] for track in repairs), 'Preview starts do not match')
    require(baseline!=repairs[0], 'The two 2M policies appear identical')
    payload = json.dumps([baseline,repairs],allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    panel = (HERE/'panel.html').read_text(encoding='utf-8')
    panels = []
    for index,title in enumerate(['Fixed baseline','Support penalty']):
        panels.append(panel.replace('%ARM%',f'R{index}').replace('%TITLE%',title).replace('%ID%',str(index)))
    markup = (HERE/'replay.html').read_text(encoding='utf-8')
    tag = '4E.06 · LOCAL TEST' if demo else '4E.13'
    marks = ''.join(f'<button id="step{i}" aria-pressed="{str(n==steps[-1]).lower()}" aria-label="R1 at {n} million steps">{n}M</button>' for i,n in enumerate(steps))
    if demo:
        evaluation = ''
    else:
        from evaluations import build as assessment
        evaluation = assessment(STUDY/'archive/results/p4e13')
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
    clips = 1 + len(steps)
    print(f'{target} · {target.stat().st_size:,} bytes · {clips} verified clips · {clips*200} frames')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='Test the archived Phase 4E.06 pair inside the play directory.')
    build(parser.parse_args().demo)
