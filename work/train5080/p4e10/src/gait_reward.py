"""Single heel-lowering term on measured foot support. U inherits C unchanged."""
import mujoco as mj
from reference import Walk as PriorWalk, feet, touches, unit, TARGET

def credit(h, age, was_low, progress):
    # Linear gradient even in high toe support. Two loaded samples for the bonus.
    b=30.*(.17-min(.20,max(.02,h)))
    if h<=.02 and was_low:b+=1.5
    return b*unit((28-age)/12)*(progress if b>0 else 1.)

class Walk(PriorWalk):
    def __init__(self,env,arm):
        assert arm in ('heel0','heel1')
        super().__init__(env,'cadence1')
        self.correct=arm=='heel1'
    def reset(self,**kwargs):
        self.age=[0,0]
        self.low=[False,False]
        return super().reset(**kwargs)
    def step(self,action):
        result=super().step(action)
        if not self.correct:return result
        obs,r,term,trunc,info=result
        # Use the existing contact solution from the last physics substep.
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
        count=0
        progress=unit(self.vel/TARGET)
        for j,load in enumerate(loads):
            if load<.05*self.weight:
                self.age[j]=0
                self.low[j]=False
                continue
            count+=1
            self.age[j]+=1
            h=float(d.xanchor[self.ankle[j],2])-.06
            delta+=credit(h,self.age[j],self.low[j],progress)
            self.low[j]=h<=.02
        return obs,r+delta/max(1,count),term,trunc,info
