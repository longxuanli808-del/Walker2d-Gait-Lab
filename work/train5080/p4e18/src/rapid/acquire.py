"""Replay a verified checkpoint in stock Walker2d with passive force sensors."""
import hashlib
from datetime import datetime,timezone
from sample import publish,action,TASK
import sensors
import gymnasium as gym
import numpy as np
from protocol import STARTS,score_trace

def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()

def evaluate(out,net,vec,seed,g,stage,n,h):
    assert not vec.training and not vec.norm_reward
    assert h['steps']==n
    label=f's{seed}-{g}-{n//1000000}M'
    dest=out/'diagnostics'
    dest.mkdir()
    datafile=dest/(label+'.npz')
    summary=dest/(label+'.json')
    starts=list(STARTS)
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
    tmp=datafile.with_suffix('.partial')
    with tmp.open('wb') as f:np.savez_compressed(f,**alltr)
    tmp.replace(datafile)
    rec=dict(label=label,starts=starts,train_seed=seed,group=g,steps=n,episodes=rows,
             mg_N=probe.mg,sha256=sha(datafile),checkpoint=h,recorded=now())
    publish(summary,rec)
    score=score_trace(rec,datafile)
    assert [r['start'] for r in score['rows']]==starts
    score.update(stage=stage,seed=seed,group=g,steps=n,checkpoint=h,trace_sha256=rec["sha256"])
    publish(out/'score.json',score)
    return score
