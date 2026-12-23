"""Render available B2 milestones and the final montage from the captured evaluation poses."""
import argparse, fcntl, json, os, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
NODE=ROOT/'runtime/bin/node'
FF=next((ROOT/'packages/imageio_ffmpeg/binaries').glob('ffmpeg-*'))
RENDER=ROOT/'render.js'
BASE=[str(FF),'-hide_banner','-nostdin','-v','error','-xerror']

def check(video,frames):
    r=subprocess.run([*BASE,'-i',str(video),'-map','0:v:0','-progress','pipe:1','-f','null','-'],check=True,capture_output=True,text=True,timeout=180)
    actual=int([s.split('=')[1] for s in r.stdout.splitlines() if s.startswith('frame=')][-1])
    if actual!=frames:raise RuntimeError(f'Frame count {actual} != {frames} for {video.name}')

def render(art,clip,data,dst,tmp):
    fps=float(data['fps'])
    if not 1<=fps<=120 or not data['frames']:raise ValueError('Invalid frame count / fps')
    output=tmp/dst.name
    cmd=[*BASE,'-f','rawvideo','-pixel_format','rgba','-video_size','1280x720','-framerate',str(fps),'-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-movflags','+faststart',str(output)]
    with subprocess.Popen([str(NODE),str(RENDER),str(art),str(clip)],stdout=subprocess.PIPE) as src:
        try:
            subprocess.run(cmd,stdin=src.stdout,check=True,timeout=300)
        finally:
            src.stdout.close()
        if src.wait(timeout=10)!=0:raise RuntimeError('Canvas renderer failed')
    check(output,len(data['frames']))
    output.replace(dst)

def movie_batch(input_root,art,out,tmp):
    state=json.loads((input_root/'state.json').read_text('utf8'))
    movies=[]; count=0; fps_set=set()
    steps=list(dict.fromkeys(state['milestones']))
    for step in steps:
        if type(step)!=int or step<0:raise ValueError('Missing numeric step count')
        if step not in state['clips']:continue
        clip=input_root/f'clip-{step}.json'
        if not clip.is_file():continue
        data=json.loads(clip.read_text('utf8'))
        if step!=data['steps']:raise ValueError(f'Clip {clip} has inconsistent step label')
        dst=out/f'B2-{step:07d}.mp4'
        if not dst.exists():
            render(art,clip,data,dst,tmp)
            print(f'{dst.name} · {len(data["frames"])} frames @ {data["fps"]} fps',flush=True)
        count+=len(data['frames'])
        fps_set.add(float(data['fps']))
        movies.append(dst)
    combined=out/'B2-journey.mp4'
    if len(steps)==7 and len(movies)==len(steps) and not combined.exists():
        if len(fps_set)!=1:raise ValueError('Frame rate changed between clips')
        concat=tmp/'list.ffconcat'
        concat.write_text(''.join('file ../'+m.name+'\n' for m in movies),encoding='utf8')
        fresh=tmp/combined.name
        subprocess.run([*BASE,'-f','concat','-safe','0','-i',str(concat),'-c','copy','-movflags','+faststart',str(fresh)],check=True,timeout=150)
        check(fresh,count)
        fresh.replace(combined)
        print(f'{combined.name} · {count} frames · {count/next(iter(fps_set)):.2f}s',flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for item in ('input','art','output'):ap.add_argument('--'+item,required=True,type=Path)
    args=ap.parse_args()
    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    # Lock the actual output directory to avoid racing two exporters.
    fd=os.open(output,os.O_RDONLY)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print('Export already active');return
        with tempfile.TemporaryDirectory(dir=output,prefix='.b2-') as td:
            movie_batch(args.input.resolve(),args.art.resolve(),output,Path(td))
    finally:os.close(fd)

if __name__=='__main__': main()
