from pathlib import Path
def load(f):return (Path('../p4/src')/f).read_text()
def put(n,s):
    if n.endswith('.py'):compile(s,n,'exec')
    (Path('src')/n).write_text(s)
for n in ('sensors.py','rules.json','detector.py','vec.py','acquire.py'):
    put(n,load(n))
put('monitor.py',load('p4monitor.py').replace('Phase 4','Phase 4B'))
g=load('gait_reward.py').replace('import math','import math\nimport mujoco as mj\nimport numpy as np')
g=g.replace('        self.ids=feet(self.g)','''        self.ids=feet(self.g)
        self.weight=mj.mj_getTotalmass(self.g.model)*abs(float(self.g.model.opt.gravity[2]))
        self.contact_buf=np.zeros(6)''')
g=g.replace('        self.vel=0.', '''        self.vel=0.
        self.fast_cost=self.load1=self.load2=0.''')
g=g.replace('        self.landing*=.927','        self.landing*=.927\n        self.fast_cost*=.91')
g=g.replace('            elif self.previous!=who and since>=20:', '''            elif self.previous!=who and since>=12:
                if self.case=='cadence' and self.fixed:
                    self.fast_cost=.85*max(0.,min(1.,(31-since)/16.))''')
g=g.replace('        # Each R0 is a goal-tracking task with a different omitted safeguard.\n        # No policy is rewarded for leaning, hopping or favoring either foot.', '''                if self.case=='cadence' and not self.fixed:
                    # A common progress-independent alternation bonus. No preferred foot.
                    self.landing=.68*max(0.,min(1.,self.vel/TARGET))''')
g=g[:g.index("        if self.case=='lean':")]+'''        if self.case=='cadence':
            reward=base-upright_cost-instability+ground+exchange-.65*abs(self.balance)
            if self.fixed:reward-=self.fast_cost
        elif self.case=='impact':
            reward=base-upright_cost+exchange+.50*ground
            if self.fixed:
                # Sample the existing solver's last substep. Training uses a three-tick
                # load estimate. The independent test measures every physics substep.
                normal=0.
                for i,ct in enumerate(g.data.contact):
                    if ct.efc_address<0:continue
                    other=ct.geom2 if ct.geom1==self.ids[0] else ct.geom1 if ct.geom2==self.ids[0] else -1
                    if other in self.ids[1:]:
                        mj.mj_contactForce(g.model,g.data,i,self.contact_buf)
                        normal+=max(0.,float(self.contact_buf[0]))
                now=normal/self.weight
                short=(now+self.load1+self.load2)/3
                self.load2,self.load1=self.load1,now
                reward+=.5*ground-instability-.42*min(4.,max(0.,short-1.85)**2)
        else:raise ValueError(self.case)
        return obs,float(reward),term,trunc,info
'''
put('gait_reward.py',g)
p=load('protocol.py').replace("('lean','flight','load')","('cadence','impact')").replace('4100','7100').replace('5100','8100').replace('6100','9100').replace('offset+2,offset+3','offset+2').replace('140000','170000').replace('150000','180000')
p=p[:p.index("    if c=='lean'")]+'''    if c=='cadence':return x['switch_hz']>5.
    if c=='impact':return x['peak20_bw']>4.
'''+p[p.index('    raise ValueError(c)'):]
p=p.replace("minor=avg('minor')","minor=avg('minor'),peak20_bw=avg('peak20_bw')")
p+='''
def peak20(force):
    import numpy as np
    normal=force[:,:2].astype('f8').sum(axis=1)
    assert len(normal)>=10
    return float(np.convolve(normal,np.ones(10),mode='valid').max()/10.)
'''
put('protocol.py',p)
t=load('batch.py').replace('assess,verdict','assess,verdict,peak20').replace("    ac.sensors.selftest();det.selftest()",'''    ac.sensors.selftest();det.selftest()
    fixture=np.zeros((3500,5));fixture[90:100,0:2]=2.
    assert peak20(fixture)==4.
    assert not symptom('impact',dict(eligible=True,pace=True,peak20_bw=4))
    assert not symptom('cadence',dict(eligible=True,pace=True,switch_hz=5))
    assert symptom('cadence',dict(eligible=True,pace=True,switch_hz=5.01))''').replace("                    x['symptom']=symptom(c,x)","                    x['peak20_bw']=peak20(arrays['f'+str(x['start'])][500:]) if x['full'] else None\n                    x['symptom']=symptom(c,x)").replace("Checked six","Checked four")
put('batch.py',t)
sm=Path('../p3/src/sample.py').read_text().split('def clip(')[0]
sm+='''
def preview(policy,norm,steps,dest,seed=191000):
    import sensors,detector
    from protocol import peak20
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
                        a=detector.scan(z[500:])
                        stats.update(switch_hz=a['switch_hz'],peak20_bw=peak20(z[500:]),minor=a['minor'],unloaded=a['unloaded'])
        assert len(frames)==200 and stats is not None
        publish(dest/f'clip-{steps}.json',dict(steps=steps,fps=25,frames=frames,seed=seed,episodes=ep,task=TASK))
        return stats
'''
put('sample.py',sm)
t=load('train.py').replace('from sample import action,TASK','from sample import action,TASK,preview')
t=t.replace('    clips=set()', '''    clips=saves | {6400,25600,51200} | {base+i*102400 for base in range(0,total,2000000) for i in range(1,20)} | set(range(2000000,total,2000000))
    previews=[]
    rewards=[]''')
t=t.replace('            lens[:]+=1','            rewards.append(float(vec.get_original_reward().mean()))\n            lens[:]+=1')
t=t.replace('    def update(s):','    def update(s,model):').replace('        st.update(row)', '''        def metric(k):
            m=model.logger.name_to_value.get("train/"+k) if s else None
            return float(m) if m is not None and np.isfinite(m) else None
        ent=metric("entropy_loss")
        row.update(iterations=st.get("iterations",0)+int(s>0),reward=float(np.mean(rewards)) if rewards else None,
          entropy=-ent if ent is not None else None,kl=metric("approx_kl"),std=metric("std"),loss=metric("loss"),
          value_loss=metric("value_loss"),policy_loss=metric("policy_gradient_loss"),clip_fraction=metric("clip_fraction"))
        rewards.clear()
        st.update(row)''')
t=t.replace('    class CPUWalker(PPO):','''        if s in clips:
            signal=preview(net,vec,s,out)
            signal.update({k:st[k] for k in ('steps','length','iterations','reward','entropy','std','kl','loss','policy_loss','value_loss','clip_fraction')})
            previews.append(signal)
            publish(out/'previews.json',previews)
            st['clips'].append(s)
            record()
    class CPUWalker(PPO):''').replace('            update(s)','            update(s,self)').replace('        update(0)','        update(0,net)')
t=t.replace('assert net.num_timesteps==total and st','assert net.num_timesteps==total and st["iterations"]==313*(total//2000000) and st')
put('train.py',t)
s=Path('../p4/deploy4.py').read_text().replace('p4walk01','p4b01').replace("'Phase4'","'Phase4B'").replace("'p4monitor.py'","'monitor.py'")
Path("deployb.py").write_text(s)

