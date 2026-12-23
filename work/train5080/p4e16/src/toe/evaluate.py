"""Fixed 20-start endpoint evaluation. Save all actions, poses and forces."""
import hashlib

import numpy as np

import detector
import protocol
from sample import action, TASK, publish


def score(rec, datafile):
    rows = detector.score(rec, datafile)
    with np.load(datafile, allow_pickle=False) as z:
        for row in rows:
            key = str(row["start"])
            protocol.inspect_walk(row, z["p"+key], z["f"+key])
    assert len(set(r["initial_hash"] for r in rows)) == 20
    return dict(protocol.label(rows, rec["steps"]), rows=rows)


def panel(net, vec, out, seed, stage, checkpoint, dev=False):
    import gymnasium as gym
    import sensors
    assert not vec.training and not vec.norm_reward
    starts = range(1620000, 1620020) if dev else range(1610000, 1610020)
    split = "development" if dev else "evaluation"
    datafile = out / (split + ".npz")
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

    tmp = datafile.with_suffix(".part")
    with tmp.open("xb") as f:
        np.savez_compressed(f, **alltr)
    tmp.replace(datafile)
    rec = dict(group=stage, train_seed=seed, steps=checkpoint["steps"], checkpoint=checkpoint,
               starts=starts, episodes=rows, mg_N=probe.mg, sha256=hashlib.sha256(datafile.read_bytes()).hexdigest())
    publish(datafile.with_suffix(".json"), rec)
    return score(rec, datafile)
