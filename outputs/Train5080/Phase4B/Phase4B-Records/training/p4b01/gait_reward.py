"""The only treatment. Native dynamics, action space, observation and termination are unchanged."""
import math
import mujoco as mj
import numpy as np
import gymnasium as gym
TARGET=1.30
def feet(g):
    return tuple(g.model.geom(name).id for name in ('floor','foot_geom','foot_left_geom'))
def touches(data,ids):
    floor,r,l=ids
    a=b=False
    for c in data.contact:
        other=c.geom2 if c.geom1==floor else c.geom1 if c.geom2==floor else -1
        if other==r:a=True
        if other==l:b=True
    return a,b

class Walk(gym.Wrapper):
    def __init__(self,env,arm):
        super().__init__(env)
        self.case=arm[:-1]
        self.fixed=arm[-1]=="1"
        self.g=env.unwrapped
        self.ids=feet(self.g)
        self.weight=mj.mj_getTotalmass(self.g.model)*abs(float(self.g.model.opt.gravity[2]))
        self.contact_buf=np.zeros(6)
        assert abs(self.g.dt-.008)<1e-9
    def reset(self,**kwargs):
        self.balance=0.
        self.vel=0.
        self.fast_cost=self.load1=self.load2=0.
        self.previous=0
        self.support_time=self.air=self.double=self.t=0
        self.landing=0.
        return self.env.reset(**kwargs)
    def step(self,action):
        obs,raw,term,trunc,info=self.env.step(action)
        g=self.g
        self.t+=1
        r,l=touches(g.data,self.ids)
        self.air=0 if (r or l) else self.air+1
        self.double=self.double+1 if r and l else 0
        speed=info['x_velocity']
        self.vel+=.10*(speed-self.vel)
        err=abs(self.vel-TARGET)
        tracking=1.70*(1-min(1.8,err/TARGET))+.32*math.exp(-4*err*err)
        tilt=abs(float(g.data.qpos[2]))
        upright_cost=.76*min(1.8,(tilt/.39)**2)
        instability=.14*min(2.5,float(g.data.qvel[1])**2)+.04*min(4.,float(g.data.qvel[2])**2)
        # A single contact transition cannot earn a large pulse. Require a new support
        # foot in front, elapsed support time, and sustained forward progression.
        self.landing*=.927
        self.fast_cost*=.91
        if r!=l:
            who=1 if r else -1
            since=self.t-self.support_time
            if not self.previous:
                self.previous=who
                self.support_time=self.t
            elif self.previous!=who and since>=12:
                if self.case=='cadence' and self.fixed:
                    self.fast_cost=.85*max(0.,min(1.,(31-since)/16.))
                lead=who*(g.data.geom_xpos[self.ids[1],0]-g.data.geom_xpos[self.ids[2],0])
                self.landing=.68*max(0.,min(1.,(lead-.06)/.26))*max(0.,min(1.,self.vel/TARGET))
                self.support_time=self.t
                self.previous=who
                if self.case=='cadence' and not self.fixed:
                    # A common progress-independent alternation bonus. No preferred foot.
                    self.landing=.68*max(0.,min(1.,self.vel/TARGET))
        ground=-(.28+.84*min(1.,self.air/11)) if self.air else 0.
        exchange=(.12 if r!=l else 0.)+self.landing
        exchange-=.32*min(1.,max(0.,(self.double-18)/25))
        exchange-=.45*min(1.,max(0.,(self.t-self.support_time-77)/50))
        self.balance=.988*self.balance+.012*(int(r)-int(l))
        base=raw-speed+tracking
        if self.case=='cadence':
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
