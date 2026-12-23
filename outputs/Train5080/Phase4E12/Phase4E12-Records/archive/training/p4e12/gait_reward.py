"""One arm reproduces H. V4 adjusts startup and loaded posture. No dynamics changes."""
import math
import mujoco as mj
from reference import Walk as PriorWalk,feet,touches,unit,TARGET

# 15,625 ticks per environment x 128 parallel environments = 2,000,000 transitions.
LIMITS=((.02,1.185),)*4
INTERVAL=15625

def credit(h, age, was_low, progress):
    b=30.*(.17-min(.20,max(.02,h)))
    if h<=.02 and was_low:b+=1.5
    return b*unit((28-age)/12)*(progress if b>0 else 1.)


def posture(h,z,age,prev,progress,pitch,flex):
    # Magnitude of the vertical heel-to-toe offset in units of foot length.
    # A modest knee bend is rewarded near level, never extra credit for a crouch.
    near=math.exp(-max(0.,h-.017)/.030)
    low=prev is not None and max(h,prev)<=.02
    hold=0. if prev is None else math.exp(-max(0.,max(h,prev)-.017)/.016)
    flat=math.exp(-max(0.,abs(pitch)-.065)/.14)
    soft=math.exp(-((flex-.16)/.24)**2)
    trunk=math.exp(-max(0.,z-1.185)/.045)
    joint=flat*(.90+.55*soft)
    base=.65*unit((.17-h)/.15)+1.10*near+.75*trunk+1.15*hold+.90*int(low)
    weight=progress*unit((44-age)/16)
    return (base+joint)*weight,joint*weight

def startup(t,sep,vertical,angle,omega,z,term):
    # Symmetric between legs. Encourage separating the feet before the first transfer.
    weight=unit((250-t)/75.)
    split=unit((t-12)/38.)*unit((150-t)/40.)
    down=unit((1.10-z)/.20)
    descent=unit((-vertical-.36)/1.0)
    tilt=unit((abs(angle)-.12)/.25)
    turn=unit((abs(omega)-1.0)/2.)
    return weight*(1.15*split*unit(abs(sep)/.23)-1.4*down-1.05*descent-.70*tilt-.25*turn-8.*int(term))

class Walk(PriorWalk):
    def __init__(self,env,arm):
        assert arm in ('heel0','heel1')
        super().__init__(env,'cadence1')
        self.v4=arm=='heel1'
        self.ticks=0
        self.knees=[self.g.model.joint(k).id for k in ('leg_joint','leg_left_joint')]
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
        delta=joint=0.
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
            if self.v4:
                pitch=10.*(float(d.xanchor[self.ankle[j],2])-float(d.geom_xpos[self.ids[1+j],2]))
                # Relative angle of thigh and shank, derived at the final contact substep.
                a=d.xanchor[self.hip]-d.xanchor[self.knees[j]]
                b=d.xanchor[self.knees[j]]-d.xanchor[self.ankle[j]]
                flex=math.acos(max(-1.,min(1.,float(a[0]*b[0]+a[2]*b[2])/.225)))
                v,k=posture(h,z,self.age[j],prev,progress,pitch,flex)
                delta+=v*unit((self.t-40)/110.)
                joint+=k*unit((self.t-40)/110.)
            else:
                delta+=credit(h,self.age[j],prev is not None and prev<=.02,progress)
            self.previous[j]=h
        bonus=delta/max(1,count)
        stability=0.
        if self.v4 and self.t<250:
            sep=float(d.xanchor[self.ankle[0],0]-d.xanchor[self.ankle[1],0])
            stability=startup(self.t,sep,float(d.qvel[1]),float(d.qpos[2]),float(d.qvel[2]),float(d.qpos[1]),term)
        info['foot_trace']=(self.ticks,count,hits,clears,bonus,z,stability,joint/max(1,count))
        return obs,r+bonus+stability,term,trunc,info


def selftest():
    assert abs(credit(.02,2,True,1)-6)<1e-9 and credit(.02,28,True,1)==0
    def test(h=.015,p=.04,k=.16):
        return posture(h,1.18,10,h,1.,p,k)[0]
    assert abs(test()-6.)<1e-9 and test()>test(.03)>test(.1)
    assert test()>test(p=.30) and test()>test(k=0)>test(k=1)
    assert posture(.01,1.18,44,.01,1.,0,.16)==(0.,0.)
    assert startup(80,.25,0.,0.,0.,1.18,False)==startup(80,-.25,0.,0.,0.,1.18,False)>startup(80,0,0.,0.,0.,1.18,False)
    assert startup(115,0.,-1.,0.,0.,1.04,False)<0
    assert startup(250,.3,-2.,.5,3.,.78,True)==0
