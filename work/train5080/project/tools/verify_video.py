"""Test offscreen rendering and encoding using untrained physics only."""
from pathlib import Path
import json
import subprocess
import sys
import os

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if Path(sys.prefix).resolve() != (ROOT / '.venv').resolve():
    raise RuntimeError("Use the project's virtual environment")
import numpy as np
import gymnasium as gym
import imageio_ffmpeg as ff

def run(name):
    env = gym.make(name, render_mode='rgb_array', width=640, height=480)
    movie = ROOT/'videos'/'_installation'/(name+'-check.mp4')
    movie.parent.mkdir(parents=True,exist_ok=True)
    try:
        env.reset(seed=42)
        first=env.render()
        print(name, first.shape, first.std(), flush=True)
        if first.shape != (480,640,3) or first.std() < 1:
            raise RuntimeError("Invalid offscreen frame")
        writer=ff.write_frames(str(movie), (640,480), fps=env.metadata['render_fps'], codec='libx264',pix_fmt_out='yuv420p',output_params=['-movflags','+faststart'])
        writer.send(None)
        try:
            for i in range(36):
                writer.send(np.ascontiguousarray(env.render()))
                _,_,done,truncated,_=env.step(np.zeros(env.action_space.shape,dtype=env.action_space.dtype))
                if done or truncated:env.reset(seed=42+i)
        finally:
            writer.close()
        frames,_ = ff.count_frames_and_secs(str(movie))
        if frames!=36:raise RuntimeError(f'Unexpected frame count {frames}')
        subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
        print("MP4 decode OK",movie,frames,flush=True)
        return {'path':movie.relative_to(ROOT).as_posix(),'frames':frames,'bytes':movie.stat().st_size,'fps':env.metadata['render_fps']}
    finally:
        env.close()
if __name__=='__main__':
    report = {n:run(n) for n in ['Walker2d-v5','Humanoid-v5']}
    folder=ROOT/'results'/'installation'
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'video.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
