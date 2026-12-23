"""Independent policy evaluation and side-view kinematics for Walker2d-v5."""
import json, time, os, math
from pathlib import Path
import numpy as np
import gymnasium as gym
import mujoco

TASK='Walker2d-v5'

def publish(path, data):
    tmp = path.with_name(path.name+'.part')
    tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
    for i in range(30):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if i==29: raise
            time.sleep(.025)

def action(policy, norm, obs):
    return policy.predict(norm.normalize_obs(np.asarray(obs)),deterministic=True)[0]

def point(pos):
    return [round(float(pos[0]),5),round(float(pos[2]),5)]

def joints(env, kin):
    g=env.unwrapped
    kin.qpos[:]=g.data.qpos
    mujoco.mj_fwdPosition(g.model,kin)
    hip=kin.xanchor[g.model.joint('thigh_joint').id]
    top=2*kin.body('torso').xpos-hip
    legs=[]
    for suffix in ('','_left'):
        knee=kin.xanchor[g.model.joint('leg'+suffix+'_joint').id]
        ankle=kin.xanchor[g.model.joint('foot'+suffix+'_joint').id]
        toe=2*kin.geom('foot'+suffix+'_geom').xpos-ankle
        assert abs(np.linalg.norm(toe-ankle)-.2)<.0001
        legs.append([point(knee),point(ankle),point(ankle),point(toe)])
    return dict(hip=point(hip),shoulder=point(top),legs=legs,camera=round(float(kin.qpos[0]),5))

def clip(policy,norm,steps,dest,seed=73000):
    # One 8 second window at physical speed. All resets are explicit; no interpolation across episodes.
    with gym.make(TASK) as env:
        g=env.unwrapped
        assert abs(g.dt-0.008)<1e-9
        kin=mujoco.MjData(g.model)
        frames=[]
        ep=0
        ended=True
        for i in range(1000):
            if ended:
                obs,_=env.reset(seed=seed+ep)
                ep+=1
                startx=float(g.data.qpos[0])
                reward=0.
                speed=0.
                ended=False
            if i%5==0:
                item=joints(env,kin)
                item.update(episode=ep,speed=round(speed,3),distance=round(float(g.data.qpos[0])-startx,4),
                            reward=round(reward,3),sample=i)
                frames.append(item)
            obs,r,term,trunc,info=env.step(action(policy,norm,obs))
            reward+=float(r)
            speed=float(info['x_velocity'])
            ended=term or trunc
        out=dict(steps=steps,fps=25,frames=frames,seed=seed,episodes=ep,task=TASK)
        publish(dest/f'clip-{steps}.json',out)
        return out

def evaluation(policy,norm,dest,key,count=20,heartbeat=None):
    """Fixed held-out seeds. Statistics describe raw environment returns."""
    records=[]
    with gym.make(TASK) as env:
        g=env.unwrapped
        ids={name:g.model.geom(name).id for name in ['floor','foot_geom','foot_left_geom']}
        for n in range(count):
            seed=91000+n
            obs,_=env.reset(seed=seed)
            x0=float(g.data.qpos[0])
            total=0.
            contacts=[0,0]
            flight=0
            last=None
            switches=0
            for step in range(1,1001):
                obs,r,term,trunc,info=env.step(action(policy,norm,obs))
                total+=float(r)
                touched=set()
                for c in g.data.contact:
                    pair=(c.geom1,c.geom2)
                    if ids['floor'] in pair:touched.update(pair)
                a,b=(ids['foot_geom'] in touched, ids['foot_left_geom'] in touched)
                contacts[0]+=int(a);contacts[1]+=int(b)
                if not (a or b):flight+=1
                if a!=b:
                    if last is not None and a!=last:switches+=1
                    last=a
                if term or trunc:break
            distance=float(g.data.qpos[0])-x0
            records.append(dict(seed=seed,steps=step,seconds=round(step*g.dt,4),reward=round(total,4),
                          distance=round(distance,4),speed=round(distance/(step*g.dt),4),
                          terminated=bool(term),timeout=bool(trunc),right=contacts[0],left=contacts[1],
                          flight=flight,exclusive_support_switches=switches))
            if heartbeat:heartbeat(n+1)
    result={'episodes':records,'means':{k:round(float(np.mean([s[k] for s in records])),4) for k in
                          ('steps','seconds','reward','distance','speed','right','left','flight','exclusive_support_switches')},
            'healthy_at_limit':sum(r['timeout'] and not r['terminated'] for r in records)}
    publish(dest/f'eval-{key}.json',result)
    return result

