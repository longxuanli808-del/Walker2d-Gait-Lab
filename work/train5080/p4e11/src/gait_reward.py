"""One arm reproduces H. V3 replaces only the loaded-foot term. No dynamics changes."""
import math
import mujoco as mj
from reference import Walk as PriorWalk,feet,touches,unit,TARGET

# 15,625 ticks per environment x 128 parallel environments = 2,000,000 transitions.
LIMITS=((.11,1.275),(.08,1.245),(.05,1.215),(.02,1.185))
INTERVAL=15625

def credit(h, age, was_low, progress):
    b=30.*(.17-min(.20,max(.02,h)))
    if h<=.02 and was_low:b+=1.5
    return b*unit((28-age)/12)*(progress if b>0 else 1.)

def staged(h,z,age,prev,progress,limits):
    # Smooth, nonnegative, bounded terms. No extra credit for a deeper crouch.
    ht,zt=limits
    height=math.exp(-max(0.,h-ht)/.036)
    trunk=math.exp(-max(0.,z-zt)/.045)
    hold=0. if prev is None else math.exp(-max(0.,max(prev,h)-ht)/.018)
    low=prev is not None and max(h,prev)<=.02
    value=1.2*unit((.17-h)/.15)+1.3*height+1.2*trunk+1.3*hold+float(low)
    return value*unit((44-age)/16)*progress

class Walk(PriorWalk):
    def __init__(self,env,arm):
        assert arm in ('heel0','heel1')
        super().__init__(env,'cadence1')
        self.v3=arm=='heel1'
        self.ticks=0
        self.root_id=self.g.model.body('torso').id
    def reset(self,**kwargs):
        self.age=[0,0]
        self.previous=[None,None]
        return super().reset(**kwargs)
    def step(self,action):
        obs,r,term,trunc,info=super().step(action)
        limits=LIMITS[min(3,self.ticks//INTERVAL)]
        self.ticks+=1
        d=self.g.data
        floor,right,left=self.ids
        loads=[0.,0.]
        for i in range(d.ncon):
            ct=d.contact[i]
            if ct.efc_address<0:continue
            foot=ct.geom2 if ct.geom1==floor else ct.geom1 if ct.geom2==floor else -1
            if foot!=right and foot!=left:continue
            mj.mj_contactForce(self.g.model,d,i,self.buf)
            loads[int(foot==left)]+=max(0.,float(self.buf[0]))
        delta=0.
        count=hits=clears=0
        progress=unit(self.vel/TARGET)
        z=float(d.xpos[self.root_id,2])
        for j,load in enumerate(loads):
            if load<.05*self.weight:
                self.age[j]=0
                self.previous[j]=None
                continue
            count+=1
            self.age[j]+=1
            h=float(d.xanchor[self.ankle[j],2])-.06
            prev=self.previous[j]
            if prev is not None:
                hits+=int(max(prev,h)<=limits[0])
                clears+=int(max(prev,h)<=.02)
            if self.v3:
                delta+=staged(h,z,self.age[j],prev,progress,limits)
            else:
                delta+=credit(h,self.age[j],prev is not None and prev<=.02,progress)
            self.previous[j]=h
        bonus=delta/max(1,count)
        info['foot_trace']=(self.ticks,count,hits,clears,bonus,z)
        return obs,r+bonus,term,trunc,info

def selftest():
    assert abs(credit(.02,2,True,1)-6)<1e-9 and credit(.02,28,True,1)==0
    for t in LIMITS:
        def f(h,z=1.20):
            return staged(h,z,2,h,1.,t)
        assert f(.02)>=f(.08)>f(.12)>f(.16)
        assert f(.12,1.18)>f(.12,1.32)>f(.12,1.39)
        assert f(.01,1.1)==6 and f(-.05,1.08)==6
        assert staged(.01,1.18,44,.01,1,t)==staged(.02,1.1,2,.01,0,t)==0
        assert staged(.01,1.18,2,None,1,t)<staged(.01,1.18,2,.01,1,t)
