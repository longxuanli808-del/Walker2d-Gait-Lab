"""The only treatment. Native dynamics, action space, observation and termination are unchanged."""
import math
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
        assert abs(self.g.dt-.008)<1e-9
    def reset(self,**kwargs):
        self.balance=0.
        self.vel=0.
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
        if r!=l:
            who=1 if r else -1
            since=self.t-self.support_time
            if not self.previous:
                self.previous=who
                self.support_time=self.t
            elif self.previous!=who and since>=20:
                lead=who*(g.data.geom_xpos[self.ids[1],0]-g.data.geom_xpos[self.ids[2],0])
                self.landing=.68*max(0.,min(1.,(lead-.06)/.26))*max(0.,min(1.,self.vel/TARGET))
                self.support_time=self.t
                self.previous=who
        # Each R0 is a goal-tracking task with a different omitted safeguard.
        # No policy is rewarded for leaning, hopping or favoring either foot.
        ground=-(.28+.84*min(1.,self.air/11)) if self.air else 0.
        exchange=(.12 if r!=l else 0.)+self.landing
        exchange-=.32*min(1.,max(0.,(self.double-18)/25))
        exchange-=.45*min(1.,max(0.,(self.t-self.support_time-77)/50))
        self.balance=.988*self.balance+.012*(int(r)-int(l))
        base=raw-speed+tracking
        if self.case=='lean':
            reward=base+ground+exchange
            if self.fixed:reward-=upright_cost+instability
        elif self.case=='flight':
            reward=base-upright_cost
            if self.fixed:reward+=1.25*ground+exchange-instability
        elif self.case=='load':
            reward=base-upright_cost-instability+ground
            if self.fixed:reward+=exchange-.65*abs(self.balance)
        else:raise ValueError(self.case)
        return obs,float(reward),term,trunc,info
