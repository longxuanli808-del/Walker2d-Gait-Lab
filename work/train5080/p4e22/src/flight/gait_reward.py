"""4E.20 flight intervention. Ramp only the additional support penalty over 2M transitions."""
import math
import gymnasium as gym
import mujoco as mj
import numpy as np

TARGET=1.30
RAMP_STEPS=2_000_000

def support_scale(collected):
    """Fraction for the next synchronous step, using the fit's global transition count."""
    return min(1., collected / RAMP_STEPS)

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

def exchange_gain(lead):
    # Reduce credit for marginal exchanges. No bonus for stretching past the plateau.
    return .30+unit((lead-.10)/.08)

def support_penalty(model,data,ids,weight,buf):
    # Read contact forces on the pre-integration copy, with no change to dynamics.
    floor,rf,lf=ids
    r=l=0.
    for i in range(data.ncon):
        c=data.contact[i]
        if c.efc_address<0:continue
        foot=c.geom2 if c.geom1==floor else c.geom1 if c.geom2==floor else -1
        if foot!=rf and foot!=lf:continue
        mj.mj_contactForce(model,data,i,buf)
        if foot==rf:r+=max(float(buf[0]),0.)
        else:l+=max(float(buf[0]),0.)
    return .50 if max(r,l)<.05*weight else 0.

class Walk(gym.Wrapper):
    def __init__(self,env,arm,*,collected,n_envs):
        super().__init__(env)
        assert collected>=0 and n_envs>0 and collected%n_envs==0
        # Persist across episode resets. Every worker sees the same global count.
        self.collected=collected
        self.n_envs=n_envs
        self.case,self.fixed=arm[:-1],arm[-1]=='1'
        assert self.case in ('cadence','impact','flight') and arm[-1] in '01'
        self.coverage=arm!='cadence0'
        self.support=arm=='flight1'
        self.impact=arm=='impact1'
        self.g=g=env.unwrapped
        self.ids=feet(g)
        self.weight=mj.mj_getTotalmass(g.model)*abs(g.model.opt.gravity[2])
        self.buf=np.zeros(6)
        if self.support or self.impact:
            self.probe=mj.MjData(g.model)
            self.which=mj.mjtState.mjSTATE_INTEGRATION
            self.probe_state=np.empty(mj.mj_stateSize(g.model,self.which))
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
        self.below=[0,0]
        self.loads=[[0.,0.],[0.,0.]]
        self.last_size=None
        self.old=None
        return self.env.reset(**kwargs)
    def step(self,action):
        # Probe the first substep under the submitted action. Never solve on live data.
        if self.support or self.impact:
            m=self.g.model
            mj.mj_getState(m,self.g.data,self.probe_state,self.which)
            mj.mj_setState(m,self.probe,self.probe_state,self.which)
            self.probe.ctrl[:]=action
            mj.mj_forward(m,self.probe)
            if self.support:
                extra_cost=support_penalty(m,self.probe,self.ids,self.weight,self.buf)
                extra_cost*=support_scale(self.collected)
            else:
                load=[0.,0.]
                for ix in range(self.probe.ncon):
                    ct=self.probe.contact[ix]
                    foot=ct.geom2 if ct.geom1==self.ids[0] else ct.geom1 if ct.geom2==self.ids[0] else -1
                    if ct.efc_address<0 or foot not in self.ids[1:]:continue
                    mj.mj_contactForce(m,self.probe,ix,self.buf)
                    load[int(foot==self.ids[2])]+=max(float(self.buf[0]),0.)/self.weight
                extra_cost=0.
                for j,value in enumerate(load):
                    a,b=self.loads[j]
                    self.loads[j]=[b,value]
                    if value>=.05 and self.below[j]>=5:self.land_at[j]=self.t
                    self.below[j]=self.below[j]+1 if value<.05 else 0
                    if 0<=self.t-self.land_at[j]<10:
                        extra_cost+=.62*min(2.5,max(0.,(value+a+b)/3.-1.6)**2)
        obs,raw,term,trunc,info=self.env.step(action)
        self.collected+=self.n_envs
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
            if not self.impact and gap>=5:self.land_at[j]=self.t
            dt=self.t-self.when
            lead=x[j]-x[1-j]
            if self.last==j or gap<6 or dt<14 or lead<.10 or lift<.012:continue
            smooth=math.exp(-((lead-self.last_size)/.11)**2) if self.last_size is not None and dt<86 else 0.
            credit=.65+.55*smooth
            if self.coverage:
                # Keep base credit to disfavor not stepping. Pay for *sustained*
                # alternating strides, avoiding extra credit for rapid short cycles.
                coverage=unit(dt/46.)*unit(lead/.36)
                smooth_coverage=math.exp(-((lead-.40)/.16)**2)
                credit*=.22+coverage*(1.30+.65*smooth_coverage)
            else:
                credit*=exchange_gain(lead)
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
            if self.case=='impact':
                # Extra credit for the height of the advancing swing foot, only in single support.
                motion+=.45*progress*moving*unit((height[k]-.035)/.08)
            motion-=.12*unit(abs(vx[j])/.8)
        motion-=.32*unit((self.both-18)/25)+.33*unit((self.t-self.when-70)/50)
        motion-=.32*abs(self.imbalance)+.48*min(1.,(self.bias/.62)**2)
        airborne=(.28+.84*min(1.,self.air/11)) if self.air else 0.
        motion-=airborne
        if self.support or self.impact:
            motion-=extra_cost
        reward=raw-speed+tracking-upright-instability+motion
        return obs,float(reward),term,trunc,info
