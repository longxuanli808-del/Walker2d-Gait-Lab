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
        self.hip_id=self.g.model.joint("thigh_joint").id
        self.ankles=[self.g.model.joint(s).id for s in ("foot_joint","foot_left_joint")]
        assert abs(self.g.dt-.008)<1e-9
    def reset(self,**kwargs):
        self.bias=0.
        self.prev_x=None
        self.last_good=0
        self.last_t=0
        self.last_len=0.
        self.pulse=0.
        self.gaps=[0,0]
        self.high=[0.,0.]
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
        if self.fixed:
            value=self.repair(g,r,l,raw-speed+tracking,upright_cost,instability)
            return obs,float(value),term,trunc,info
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
        elif self.case=='impact':
            reward=base-upright_cost+exchange+.50*ground
        else:raise ValueError(self.case)
        return obs,float(reward),term,trunc,info

    def repair(self,g,r,l,base,posture,instability):
        # Motion shaping uses only simulation state, with no clock, action override or reference playback.
        d=g.data
        hip=d.xanchor[self.hip_id]
        a,b=d.geom_xpos[self.ids[1]],d.geom_xpos[self.ids[2]]
        xr,xl=float(a[0]),float(b[0])
        xr0,xl0=xr-hip[0],xl-hip[0]
        zr=a[2]-abs(a[2]-d.xanchor[self.ankles[0],2])-.06
        zl=b[2]-abs(b[2]-d.xanchor[self.ankles[1],2])-.06
        dx=xr-xl
        if self.prev_x is None:self.prev_x=(xr,xl)
        vr,vl=(xr-self.prev_x[0])*125,(xl-self.prev_x[1])*125
        self.prev_x=(xr,xl)
        pace=max(0.,min(1.,self.vel/TARGET))
        # A new credit requires a different *forward* landing after a real swing.
        # A trailing touch cannot reset the eligible side, even after a long delay.
        self.pulse*=.927
        for j,(on,z,lead,sign) in enumerate(((r,zr,dx,1),(l,zl,-dx,-1))):
            if not on:
                self.high[j]=max(self.high[j],z)
                self.gaps[j]+=1
                continue
            gap=self.gaps[j]
            lift=self.high[j]
            self.gaps[j]=0
            self.high[j]=0.
            dt=self.t-self.last_t
            if gap>=6 and sign!=self.last_good and lead>.10 and dt>=19 and lift>.012:
                size=math.exp(-((lead-.405)/.18)**2)
                rhythm=math.exp(-((dt-41)/18)**2)
                sym=math.exp(-((lead-self.last_len)/.125)**2)
                paired=self.last_good and dt<85
                self.pulse=pace*(.20+.55*size+(.65*sym+.45*rhythm if paired else 0.))
                self.last_good=sign
                self.last_t=self.t
                self.last_len=lead
        # Phase-free swing shaping. As the hip moves over the planted foot,
        # the OTHER foot should rise, pass it and come down in front.
        spring=0.
        if r!=l:
            stance,swing,h,v,sv=(xr0,xl0,zl,vl,vr) if r else (xl0,xr0,zr,vr,vl)
            phase=max(0.,min(1.,(.20-stance)/.41))
            arc=math.sin(math.pi*phase)**2
            goal=-.21*math.cos(math.pi*phase)
            align=math.exp(-((swing-goal)/.145)**2)
            clearance=math.exp(-((h-.073*arc)/.047)**2)
            follow=math.exp(-((v-(.4+3.45*arc))/2.25)**2)
            spring=pace*(.75*align+.40*clearance+.36*follow+.32*align*clearance)
            spring-=.16*min(2.,abs(sv))
        # Penalize a persistent front leg separately from contact-time imbalance.
        self.bias=.981*self.bias+.019*max(-1.,min(1.,dx/.27))
        self.balance=.988*self.balance+.012*(int(r)-int(l))
        drift=min(1.,(self.bias/.65)**2)
        center=min(2.,((xr0+xl0)/.36)**2)
        stale=min(1.,max(0.,(self.t-self.last_t-56)/44))
        # Smoothed force penalty uses the final contact solve per control tick.
        normal=0.
        for i,ct in enumerate(d.contact):
            if ct.efc_address<0:continue
            other=ct.geom2 if ct.geom1==self.ids[0] else ct.geom1 if ct.geom2==self.ids[0] else -1
            if other in self.ids[1:]:
                mj.mj_contactForce(g.model,d,i,self.contact_buf)
                normal+=max(0.,float(self.contact_buf[0]))
        now=normal/self.weight
        load=(now+self.load1+self.load2)/3.
        self.load2,self.load1=self.load1,now
        landing=min(5.,max(0.,load-1.6)**2)
        aircost=(.65+1.05*min(1.,self.air/9)) if self.air else 0.
        slow=.40*min(1.,max(0.,(self.double-10)/15))
        cost=.55*drift+.48*center+.36*stale+.30*abs(self.balance)
        strength=.76 if self.case=='impact' else .48
        if self.case=='cadence':
            cost+=.32*min(1.,max(0.,(abs(vr-vl)-4.5)/3.))
        return base-1.25*posture-1.65*instability+spring+self.pulse-cost-aircost-slow-strength*landing
