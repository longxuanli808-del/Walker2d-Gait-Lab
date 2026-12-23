"""Replay a fixed checkpoint with passive force sensors and save aligned arrays."""
import os,sys
from pathlib import Path
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
here=Path(__file__).resolve().parent;root=here.parents[1];run=here.name
sys.path.insert(0,str(here))
import hashlib,json,time
from datetime import datetime,timezone
from sample import publish,action,TASK
import sensors
import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import VecNormalize,DummyVecEnv
torch.set_num_threads(1);torch.set_num_interop_threads(1)
out=root/'results'/run/'diagnostics'
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def safe(f):
    assert f.is_relative_to(root) and '..' not in f.parts
    assert not any(x.is_symlink() or x.is_junction() for x in (f,*f.parents))
    return f
def status(msg):
    print(now(),msg,flush=True)
    publish(out/'status.json',dict(timestamp=now(),message=msg))
def tag(seed,g,n):
    return f's{seed}-{g}-{n}S'
def capture(seed,g,n,starts,hold=False):
    label=tag(seed,g,n)+('-hold' if hold else '')
    from protocol import jobkey
    if n==18000000:
        cfg=json.loads(safe(here/'study.json').read_bytes())
        h=cfg['checkpoint']
        src=safe(root/'checkpoints'/cfg['source']/('step-'+str(h['steps'])))
        path=safe(src.with_suffix('.zip'))
        norm=safe(src.with_suffix('.pkl'))
    else:
        loc=Path(run)/jobkey(g,seed)
        ck=safe(root/'checkpoints'/loc);r=safe(root/'results'/loc)
        h=next(m for m in json.loads(safe(r/'checkpoints.json').read_bytes()) if m['steps']==n)
        path=safe(ck/f'step-{n}.zip');norm=safe(ck/f'step-{n}.pkl')
    assert h['model']==sha(path) and h['norm']==sha(norm)
    datafile=safe(out/(label+'.npz'));summary=safe(out/(label+'.json'))
    if summary.exists():
        rec=json.loads(summary.read_bytes())
        assert rec['sha256']==sha(datafile) and rec['checkpoint']==h and rec['starts']==list(starts)
        return rec
    net=PPO.load(str(path),device='cpu')
    vec=VecNormalize.load(str(norm),DummyVecEnv([lambda:gym.make(TASK)]))
    vec.training=False;vec.norm_reward=False
    starts=list(starts)
    rows=[];alltr={}
    with gym.make(TASK) as env:
        env0=env.unwrapped;probe=sensors.ForceProbe(env0)
        env0._step_mujoco_simulation=probe.step
        for start in starts:
            obs,_=env.reset(seed=start)
            probe.n=0
            pos=[env0.data.qpos.copy()];vel=[env0.data.qvel.copy()]
            acts=[];rewards=[]
            for i in range(1000):
                a=action(net,vec,obs)
                obs,reward,term,trunc,info=env.step(a)
                pos.append(env0.data.qpos.copy());vel.append(env0.data.qvel.copy())
                acts.append(a);rewards.append(float(reward))
                if term or trunc:break
            assert term or trunc
            t=len(acts);seconds=t*.008
            dx=float(pos[-1][0]-pos[0][0])
            z=probe.traced()
            assert len(z)==t*4
            alltr['f'+str(start)]=z[:,:5].copy()
            alltr['p'+str(start)]=np.array(pos,dtype='<f4')
            alltr['v'+str(start)]=np.array(vel,dtype='<f4')
            alltr['a'+str(start)]=np.array(acts,dtype='<f4')
            alltr['r'+str(start)]=np.array(rewards,dtype='<f4')
            rows.append(dict(start=start,steps=t,full=bool(trunc and not term),terminated=bool(term),truncated=bool(trunc),seconds=seconds,
                 distance=dx,speed=dx/seconds,stock_return=sum(rewards),effort=float(np.mean(np.sum(np.square(acts),axis=1))),
                 angle=float(np.mean(np.abs(np.rad2deg(np.array(pos)[1:,2])))),
                 initial_hash=hashlib.sha256(pos[0].tobytes()+vel[0].tobytes()).hexdigest()))
    vec.close()
    tmp=safe(datafile.with_suffix('.partial'))
    with tmp.open('wb') as f:np.savez_compressed(f,**alltr)
    tmp.replace(datafile)
    rec=dict(label=label,starts=starts,train_seed=seed,group=g,steps=n,episodes=rows,
             mg_N=probe.mg,sha256=sha(datafile),checkpoint=h,recorded=now())
    publish(summary,rec)
    return rec
