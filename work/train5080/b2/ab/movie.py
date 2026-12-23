"""Render the 8×8 s evaluation montage from paired A/B checkpoint clips.
Usage: python3 movie.py DATA_FOLDER MOVIE.mp4
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent/'export'
NODE = TOOLS/'runtime/bin/node'
FF = next((TOOLS/'packages/imageio_ffmpeg/binaries').glob('ffmpeg-*'))
BASE = [str(FF), '-nostdin', '-hide_banner', '-v', 'error', '-xerror']
TARGETS = (0,500_000,1_000_000,2_000_000,4_000_000,6_000_000,8_000_000,10_000_000)
FPS = 25
N = 8 * FPS


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def checkpoints(folder):
    state=json.loads((folder/'state.json').read_text('utf-8'))
    choices=sorted(set(state['clips']))
    require(choices and all(type(s) is int and 0<=s<=state['total'] for s in choices),
            'Invalid state.json clip list')
    steps=[min(choices,key=lambda s:abs(s-t)) for t in TARGETS]
    require(steps[0]==0 and len(set(steps))==len(TARGETS),
            'Eight distinct checkpoints including the untrained pair are needed')
    for step in steps:
        d=json.loads((folder/f'clip-{step}.json').read_text('utf-8'))
        require(d['steps']==step, f'Clip name mismatch at {step}')
        for label in ('A','B'):
            clip=d[label]
            require(clip['fps']==FPS and len(clip['frames'])==N and clip['steps']==step,
                    f'{label} {step} needs a matching 8 s, 25 fps evaluation clip')
            for i,f in enumerate(clip['frames']):
                require(f.get('sample',i*5)==i*5, 'Inconsistent time base')
                require(len(f['contact'])==2 and isinstance(f['episode'],int) and
                        math.isfinite(f['speed']) and math.isfinite(f['tilt']),
                        f'Incorrect metric in {label} {step} at frame {i}')
    return steps


def render(folder, steps, target):
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent,prefix='.b2ab-') as td:
        temp=Path(td)/'side-by-side.mp4'
        # Embed proper chapter markers for players that offer chapter navigation.
        metadata=Path(td)/'labels.ffmeta'
        metadata.write_text(';FFMETADATA1\ntitle=B2 | Walker2d-v5 | A vs B\n'+''.join(
            f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={i*8000}\nEND={(i+1)*8000}\ntitle={step:,} steps\n'
            for i,step in enumerate(steps)),encoding='utf-8')
        source=[str(NODE),str(HERE/'movie.js'),str(folder),json.dumps(steps)]
        encode=[*BASE, '-f','rawvideo','-pixel_format','rgba','-video_size','1600x900',
                '-framerate',str(FPS),'-i','pipe:0','-f','ffmetadata','-i',str(metadata),
                '-map','0:v:0','-map_metadata','1','-map_chapters','1','-an',
                '-vf','scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
                '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
                '-c:v','libx264','-threads','4','-preset','veryfast','-crf','16',
                '-force_key_frames','expr:gte(t,n_forced*8)','-movflags','+faststart',str(temp)]
        with subprocess.Popen(source,stdout=subprocess.PIPE) as renderer:
            try:
                subprocess.run(encode,stdin=renderer.stdout,check=True,timeout=900)
            finally:
                renderer.stdout.close()
            if renderer.wait(timeout=30):
                raise RuntimeError('Canvas rendering failed')
        check=subprocess.run([*BASE,'-i',str(temp),'-map','0:v:0','-progress','pipe:1','-f','null','-'],
                             check=True,capture_output=True,text=True,timeout=200)
        n=int([s.split('=')[1] for s in check.stdout.splitlines() if s.startswith('frame=')][-1])
        require(n==len(steps)*N, f'Expected {len(steps)*N} frames, received {n}')
        temp.replace(target)
        print(f'{target} · 1600×900 · {n} frames @ {FPS} fps · {n/FPS:g} seconds · verified')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('movie',type=Path)
    args=parser.parse_args()
    require(args.movie.suffix.lower()=='.mp4','Use .mp4 as the output extension')
    folder=args.folder.resolve()
    ids=checkpoints(folder)
    print('A/B steps:', *ids, flush=True)
    render(folder,ids,args.movie.resolve())
