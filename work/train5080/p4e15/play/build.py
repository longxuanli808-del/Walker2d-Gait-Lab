"""Compare the historic R0 continuation and Plan A from their shared 6M snapshot."""
from pathlib import Path
import json
import math


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
OUT = HERE.parents[3]/'outputs/Train5080/Phase4E15/Replay.html'
ART = STUDY.parent/'p4e11/view/art.js'
SEED = 37401
PREVIEW_SEED = 406000
ARM_ID = f'flight0-{SEED}'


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


ARCHIVES = (STUDY.parent/'p4e14/archive/results/p4e14', STUDY/'archive/results/p4e15')
LEVELS = (6, 8, 10)


def read(path):
    return json.loads(path.read_bytes())


def load_clips(archives=ARCHIVES):
    records, configs, checkpoints = [], [], []
    for arm, archive in enumerate(archives):
        folder = archive/ARM_ID
        cfg = read(folder/'config.json')
        require(cfg['run'] == ('p4e14', 'p4e15')[arm] and cfg['group'] == 'flight0'
                and cfg['seed'] == SEED and cfg['reward_arm'] == 'cadence1',
                'Wrong R0 study, seed, or reward')
        require(cfg['lr'] == (.0003, .0001)[arm] and cfg['steps'] == 10_000_000,
                'Unexpected optimizer setting or endpoint')
        ck = {x['steps']:x for x in read(folder/'checkpoints.json')}
        require(all(n*1_000_000 in ck for n in LEVELS), 'Missing comparison checkpoint')
        checkpoints.append(ck)
        configs.append(cfg)
        records.append([validate(read(folder/f'clip-{n}000000.json'), n*1_000_000) for n in LEVELS])
    for field in ('task','seed','rollout','epochs','policy','target_kl','envs','batch_size',
                  'mlp','gamma','gae_lambda','feature_stats','norm_obs','norm_rew','device','lock'):
        require(configs[0][field] == configs[1][field], 'Training differs in '+field)
    require(configs[0]['files']['gait_reward.py'] == configs[1]['files']['gait_reward.py'],
            'The two R0 rewards differ')
    require(configs[1]['checkpoint'] == checkpoints[0][6_000_000] == checkpoints[1][6_000_000],
            'Different 6M models or normalization states')
    require(records[0][0] == records[1][0], 'Inconsistent motion at the shared checkpoint')
    require(all(track[0] == records[0][0][0] for side in records for track in side),
            'Preview starts differ')
    return records, checkpoints


def build(archives=ARCHIVES, target=OUT):
    test = archives != ARCHIVES
    require(not test or target.resolve() != OUT.resolve(), 'Test archive cannot publish to output')
    records, checkpoints = load_clips(archives)
    payload = json.dumps(records,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    panel = (HERE/'panel.html').read_text(encoding='utf-8')
    panels = []
    for index, title in enumerate(('Original', 'Plan A')):
        panels.append(panel.replace('%TITLE%', title).replace('%ID%',str(index))
                      .replace('%LR%', ('0.0003','0.0001')[index]))
    markup = (HERE/'replay.html').read_text(encoding='utf-8')
    tag = '4E.15 · TEMPORARY TEST FIXTURE' if test else '4E.15'
    marks = ''.join(f'<button id="step{i}" aria-pressed="{str(n==LEVELS[-1]).lower()}" aria-label="Both policies at {n} million steps">{n}M</button>' for i,n in enumerate(LEVELS))
    if __package__:
        from .evaluations import build as assessment
    else:
        from evaluations import build as assessment
    evaluation = assessment(archives, checkpoints, LEVELS)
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
    clips = 2 * len(LEVELS)
    print(f'{target} · {target.stat().st_size:,} bytes · {clips} verified clips · {clips*200} frames')


if __name__ == '__main__':
    build()
