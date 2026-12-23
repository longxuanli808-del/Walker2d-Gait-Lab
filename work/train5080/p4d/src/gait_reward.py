"""Phase 4D Walker2d rewards. Only reward changes. No helper forces, action overrides or motion playback."""
import math
import gymnasium as gym
import mujoco as mj
import numpy as np

TARGET=1.30

def feet(g):
    return tuple(g.model.geom(name).id for name in ('floor','foot_geom','foot_left_geom'))

def touches(data,ids):
    floor,rf,lf=ids
    a=b=False
    for c in data.contact:
        other=c.geom2 if c.geom1==floor else c.geom1 if c.geom2==floor else -1
        if other==rf:a=True
        if other==lf:b=True
    return a,b

def unit(x):
    return min(1.,max(0.,x))

class Walk(gym.Wrapper):
    def __init__(self,env,arm):
        super().__init__(env)
        self.case,self.fixed=arm[:-1],arm[-1]=='1'
        assert self.case in ('cadence','impact','flight') and arm[-1] in '01'
        self.g=g=env.unwrapped
        self.ids=feet(g)
        self.weight=mj.mj_getTotalmass(g.model)*abs(g.model.opt.gravity[2])
        self.buf=np.zeros(6)
        self.hip=g.model.joint('thigh_joint').id
        self.ankle=[g.model.joint(k).id for k in ('foot_joint','foot_left_joint')]
        assert abs(g.dt-.008)<1e-9
    def reset(self,**kwargs):
        self.vel=self.pulse=self.imbalance=self.bias=0.
        self.last=-1
        self.t=self.when=self.air=self.both=0
        self.high=[0.,0.]
        self.gap=[0,0]
        self.land_at=[-100,-100]
        self.loads=[[0.,0.],[0.,0.]]
        self.last_size=None
        self.old=None
        return self.env.reset(**kwargs)
    def early_contact_cost(self,d):
        # Online shaping uses the last substep per control tick. The independent
        # assessment uses all four substeps, true stance onset and per-foot peaks.
        forces=[0.,0.]
        for i,ct in enumerate(d.contact):
            if ct.efc_address<0:continue
            foot=ct.geom2 if ct.geom1==self.ids[0] else ct.geom1 if ct.geom2==self.ids[0] else -1
            if foot not in self.ids[1:]:continue
            mj.mj_contactForce(self.g.model,d,i,self.buf)
            forces[int(foot==self.ids[2])]+=max(0.,float(self.buf[0]))/self.weight
        cost=0.
        for i,now in enumerate(forces):
            a,b=self.loads[i]
            self.loads[i]=[b,now]
            if 0<=self.t-self.land_at[i]<10:
                cost+=min(2.5,max(0.,(now+a+b)/3.-1.6)**2)
        return cost
    def step(self,action):
        obs,raw,term,trunc,info=self.env.step(action)
        d=self.g.data
        self.t+=1
        on=touches(d,self.ids)
        self.air=0 if any(on) else self.air+1
        self.both=self.both+1 if all(on) else 0
        speed=float(info['x_velocity'])
        self.vel+=.10*(speed-self.vel)
        err=abs(self.vel-TARGET)
        progress=unit(self.vel/TARGET)
        tracking=1.70*(1-min(1.8,err/TARGET))+.32*math.exp(-4.*err**2)
        upright=.76*min(1.8,(float(d.qpos[2])/.39)**2)
        instability=.14*min(2.5,float(d.qvel[1])**2)+.04*min(4.,float(d.qvel[2])**2)
        x=[]; height=[]
        for k,idx in enumerate(self.ids[1:]):
            pt=d.geom_xpos[idx]
            x.append(float(pt[0]))
            height.append(float(pt[2]-abs(pt[2]-d.xanchor[self.ankle[k],2])-.06))
        if self.old is None:self.old=x
        vx=[125*(x[j]-self.old[j]) for j in (0,1)]
        self.old=x
        hip=float(d.xanchor[self.hip,0])
        self.pulse*=.92
        # An opposite toe dab behind the current foot never resets the bonus.
        for j,support in enumerate(on):
            if not support:
                self.gap[j]+=1
                self.high[j]=max(self.high[j],height[j])
                continue
            gap,lift=self.gap[j],self.high[j]
            self.gap[j]=0
            self.high[j]=0.
            if gap>=5:self.land_at[j]=self.t
            dt=self.t-self.when
            lead=x[j]-x[1-j]
            if self.last==j or gap<6 or dt<14 or lead<.10 or lift<.012:continue
            smooth=math.exp(-((lead-self.last_size)/.11)**2) if self.last_size is not None and dt<86 else 0.
            credit=.65+.55*smooth
            if self.case=='cadence':
                # Per-exchange credit with no prescribed interval versus credit
                # scaled by forward placement and time since last accepted step.
                if self.fixed:
                    credit*=unit(lead/.38)*unit(dt/35.)
                else:
                    credit+=.40
            self.pulse=progress*credit
            self.last,self.last_size,self.when=j,lead,self.t
        self.bias+=.025*(max(-1.,min(1.,(x[0]-x[1])/.24))-self.bias)
        self.imbalance+=.02*(int(on[0])-int(on[1])-self.imbalance)
        motion=.12*int(on[0]!=on[1])+self.pulse
        if on[0]!=on[1]:
            j=0 if on[0] else 1
            k=1-j
            # Reward forward swing through the midline. State-dependent, no clock.
            moving=unit(vx[k]/2.5)
            lift=unit((height[k]-.006)/.034)
            mid=math.exp(-((x[k]-hip-.06)/.22)**2)
            motion+=progress*(.37*moving*lift+.32*mid*lift)
            motion-=.12*unit(abs(vx[j])/.8)
        motion-=.32*unit((self.both-18)/25)+.33*unit((self.t-self.when-70)/50)
        motion-=.32*abs(self.imbalance)+.48*min(1.,(self.bias/.62)**2)
        airborne=(.28+.84*min(1.,self.air/11)) if self.air else 0.
        if self.case=='flight':
            motion-=(1.30 if self.fixed else .20)*airborne
        else:
            motion-=airborne
        if self.case=='impact':
            cost=self.early_contact_cost(d)
            if self.fixed:motion-=.62*cost
        reward=raw-speed+tracking-upright-instability+motion
        return obs,float(reward),term,trunc,info
