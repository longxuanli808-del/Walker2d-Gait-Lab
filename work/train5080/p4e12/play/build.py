"""Embed five paired Walker2d clips and the existing project renderer in one offline page."""
from pathlib import Path
import argparse
import json
import math
import html

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
OUT = HERE.parents[3]/'outputs/Train5080/Phase4E12/Replay.html'
ART = STUDY.parent/'p4e11/view/art.js'
SEED = 47401
ARM_IDS = [f'heel{i}-{SEED}' for i in (0, 1)]


def require(x, message):
    if not x:
        raise ValueError(message)


def validate(clip, step):
    require(clip['steps']==step and clip['task']=='Walker2d-v5' and clip['fps']==25, 'Unexpected clip header')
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


def build(demo=False):
    run='p4e11' if demo else 'p4e12'
    base=(STUDY.parent/run)/'archive/results'/run
    target=HERE/'demo.html' if demo else OUT
    read=lambda path: json.loads(path.read_bytes())
    queue=read(base/'queue.json')
    require(queue['status']=='done' and queue['keys']==ARM_IDS, 'Expected completed paired run')
    first=10 if demo else 18
    steps=list(range(first,first+9,2))
    data=[]
    initial=[]
    seeds=set()
    labels = ['H','V3'] if demo else ['H','V4']
    titles = ['Original heel reward','Staged heel reward' if demo else 'Stability and joint posture']
    for arm,key in enumerate(ARM_IDS):
        folder=base/key
        cfg=read(folder/'config.json')
        require(cfg['run']==run and cfg['reward_arm']==f'heel{arm}' and cfg['seed']==SEED, 'Wrong reward arm or run')
        require(cfg['steps']==steps[-1]*10**6 and cfg['checkpoint']['steps']==first*10**6, 'Unexpected start or endpoint')
        require(cfg['source']==('p4e10/heel1-47401' if demo else 'p4e11/heel1-47401'), 'Unexpected origin')
        initial.append(cfg['checkpoint'])
        clips=[]
        for count in steps:
            step=count*10**6
            clip=read(folder/f'clip-{step}.json')
            seeds.add(clip['seed'])
            clips.append(validate(clip, step))
        data.append(clips)
    require(seeds=={483000}, 'Expected the designated preview start')
    require(initial[0]==initial[1], 'Expected a common source model and normalizer')
    require(data[0][0]==data[1][0], 'The shared initial model has different preview tracks')
    require(all(data[0][i][0]==data[1][i][0] for i in range(len(steps))), 'Starts do not match')
    payload=json.dumps(data,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    panel=(HERE/'panel.html').read_text(encoding='utf-8')
    panels=[]
    for index,label in enumerate(labels):
        panels.append(panel.replace('%ARM%',label).replace('%TITLE%',html.escape(titles[index])).replace('%ID%',str(index)))
    markup=(HERE/'replay.html').read_text(encoding='utf-8')
    source='H' if demo else 'V3'
    tag='4E.11 · LOCAL TEST' if demo else '4E.12'
    marks=''.join(f'<button id="step{i}" aria-pressed="{str(i==4).lower()}" aria-label="{n} million steps">+{n}M</button>' for i,n in enumerate(steps))
    for key,val in dict(ART=ART.read_text(encoding='utf-8'),PANELS=''.join(panels),DATA=payload,
                        CODE=(HERE/'player.js').read_text(encoding='utf-8'),TAG=tag,MARKS=marks,SEED=next(iter(seeds)),
                        SOURCE=source,START=first,LAST=steps[-1]).items():
        require('%'+key+'%' in markup, 'Unused template field '+key)
        markup=markup.replace('%'+key+'%',str(val))
    require('src="http' not in markup and 'href="http' not in markup and 'fetch(' not in markup, 'Expected a self-contained page')
    target.parent.mkdir(exist_ok=True,parents=True)
    part=target.with_suffix('.part')
    part.write_text(markup,encoding='utf-8')
    part.replace(target)
    print(f'{target} · {target.stat().st_size:,} bytes · {len(steps)*2} verified clips · {len(steps)*400} frames')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='Render an internal check from Phase 4E.11. Never writes to the deliverable directory.')
    build(parser.parse_args().demo)
