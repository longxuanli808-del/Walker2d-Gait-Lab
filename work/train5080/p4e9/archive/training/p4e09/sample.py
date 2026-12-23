"""Independent policy evaluation and side-view kinematics for Walker2d-v5."""
import json, time, os, math
from pathlib import Path
import numpy as np
import gymnasium as gym
import mujoco

from gait_reward import feet,touches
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


def preview(policy,norm,steps,dest,case,seed=407000):
    import sensors,detector
    from protocol import inspect_walk,CHECKS
    with gym.make(TASK) as env:
        g=env.unwrapped
        kin=mujoco.MjData(g.model)
        ids=feet(g)
        probe=sensors.ForceProbe(g)
        g._step_mujoco_simulation=probe.step
        frames=[];ep=0;ended=True;stats=None
        for i in range(1000):
            if ended:
                obs,_=env.reset(seed=seed+ep)
                ep+=1
                startx=float(g.data.qpos[0]);reward=speed=0.
                ended=False;probe.n=0
                pos=[g.data.qpos.copy()]
            if i%5==0:
                item=joints(env,kin)
                item.update(contact=list(map(bool,touches(kin,ids))),tilt=round(math.degrees(float(kin.qpos[2])),3),
                  episode=ep,speed=round(speed,3),distance=round(float(g.data.qpos[0])-startx,4),
                  reward=round(reward,3),sample=i)
                frames.append(item)
            obs,r,term,trunc,info=env.step(action(policy,norm,obs))
            reward+=float(r);speed=float(info['x_velocity']);ended=term or trunc
            if ep==1:
                pos.append(g.data.qpos.copy())
                if ended or i==999:
                    z=probe.traced()[:,:5]
                    q=np.asarray(pos,dtype='<f8')
                    skip=125 if i==999 and not term else 0
                    hz=125
                    stats=dict(preview_steps=i+1,preview_full=bool(i==999 and not term),
                        speed=float((q[-1,0]-q[skip,0])*hz/(i+1-skip)),tilt=float(np.abs(np.rad2deg(q[skip+1:,2])).mean()),
                        switch_hz=None,peak20_bw=None,minor=None,unloaded=None)
                    if stats['preview_full']:
                        a=detector.evaluate(dict(full=True,steps=1000),q,z,detector.P['threshold_bw'])
                        a['full']=True
                        inspect_walk(a,q,z,case)
                        stats.update({k:a[k] for k in (*CHECKS,'pitch_deg','heel_cm','no_lower','persistent_toe','slip_fraction','left_ahead','right_ahead','lead_changes','step_asym','step_r','step_l','clear_r','clear_l','stride_ok','landing_bw','landing_max_bw','landing_r_bw','landing_l_bw','landings_r','landings_l','step_hz','placement_m','symptom','period_cv','drag_l_s','drag_r_s','step_span_s','fast_short','hard_landing','excess_flight')})
                        stats.update(switch_hz=a['switch_hz'],peak20_bw=a['peak20_bw'],minor=a['minor'],unloaded=a['unloaded'])
        assert len(frames)==200 and stats is not None
        publish(dest/f'clip-{steps}.json',dict(steps=steps,fps=25,frames=frames,seed=seed,episodes=ep,task=TASK))
        return stats
