"""Single-term contact intervention, with an exact unchanged control."""
import math
from reference import Walk as PriorWalk, feet, touches, unit, TARGET

class Walk(PriorWalk):
    def __init__(self,env,arm):
        assert arm in ('heel0','heel1')
        super().__init__(env,'cadence1')
        self.correct=arm=='heel1'
    def reset(self,**kwargs):
        self.age=[0,0]
        return super().reset(**kwargs)
    def step(self,action):
        result=super().step(action)
        if not self.correct:return result
        obs,r,term,trunc,info=result
        d=self.g.data
        on=touches(d,self.ids)
        delta=0.
        for j,contact in enumerate(on):
            self.age[j]=(self.age[j]+1) if contact else 0
            if not contact:continue
            h=max(0.,float(d.xanchor[self.ankle[j],2])-.06)
            b=.85-1.75*unit((h-.008)/.185)+.25*math.exp(-(h/.028)**2)
            if b>0:b*=unit(self.vel/TARGET)
            delta+=b*unit((28-self.age[j])/12)
        return obs,r+delta/max(1,sum(on)),term,trunc,info

