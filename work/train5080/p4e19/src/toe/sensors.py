"""Independent foot-load and slip instrumentation at the physics rate.
All forward solves use a scratch state. The dynamics themselves are not changed.
"""
import mujoco as mj
import numpy as np
from base_reward import feet

def tangential(jac,qvel,normal):
    v=jac@qvel
    return float(np.linalg.norm(v-normal*np.dot(normal,v)))

class ForceProbe:
    def __init__(self,g):
        self.g=g; m=g.model
        self.m=m; self.s=mj.MjData(m)
        self.floor,self.r,self.l=feet(g)
        assert m.geom_bodyid[self.floor]==0 and m.geom_type[self.floor]==0
        assert abs(m.opt.timestep-.002)<1e-10 and g.frame_skip==4
        self.mg=float(mj.mj_getTotalmass(m)*np.linalg.norm(m.opt.gravity))
        self.which=mj.mjtState.mjSTATE_INTEGRATION
        self.buf=np.empty(mj.mj_stateSize(m,self.which))
        self.res=np.zeros(6);self.j=np.zeros((3,m.nv))
        self.last_force=np.zeros(2)
        self.rows=np.empty((4000,6),dtype='<f4')
        self.n=0
    def capture(self,d):
        m,s=self.m,self.s
        mj.mj_getState(m,d,self.buf,self.which)
        mj.mj_setState(m,s,self.buf,self.which)
        mj.mj_forward(m,s)
        forces=[0.,0.];slip=[0.,0.];other=0.
        for h in range(s.ncon):
            ct=s.contact[h]
            if ct.efc_address<0:continue
            if ct.geom1==self.floor:gid=ct.geom2
            elif ct.geom2==self.floor:gid=ct.geom1
            else:continue
            mj.mj_contactForce(m,s,h,self.res)
            fn=float(self.res[0])
            assert fn>=-1e-7 and abs(abs(ct.frame[2])-1.)<1e-7
            if fn<=0.:continue
            if gid==self.r:i=0
            elif gid==self.l:i=1
            else:other+=fn;continue
            mj.mj_jac(m,s,self.j,None,ct.pos,int(m.geom_bodyid[gid]))
            speed=tangential(self.j,s.qvel,ct.frame[:3])
            forces[i]+=fn;slip[i]+=fn*speed
        self.rows[self.n]=[forces[0]/self.mg,forces[1]/self.mg,slip[0]/forces[0] if forces[0]>0 else 0.,slip[1]/forces[1] if forces[1]>0 else 0.,other/self.mg,float(s.time)]
        self.n+=1
    def step(self,ctrl,n_frames):
        d=self.g.data
        assert n_frames==4
        d.ctrl[:]=ctrl
        for _ in range(n_frames):
            self.capture(d)
            mj.mj_step(self.m,d)
        mj.mj_rnePostConstraint(self.m,d)
    def traced(self):
        x=self.rows[:self.n].copy()
        assert np.all(np.isfinite(x)) and (x[:,:5]>=0.).all()
        assert np.max(abs(x[:,5]-np.arange(len(x))*0.002))<1e-5
        return x

def selftest():
    import gymnasium as gym
    with gym.make('Walker2d-v5') as e,gym.make('Walker2d-v5') as ref:
        g=e.unwrapped;pr=ForceProbe(g)
        g._step_mujoco_simulation=pr.step
        for seed in (7501,7502,7503):
            eo,_=e.reset(seed=seed);ro,_=ref.reset(seed=seed);pr.n=0
            assert np.array_equal(eo,ro)
            rng=np.random.default_rng(seed)
            for _ in range(125):
                a=rng.uniform(-.3,.3,6).astype('f')
                eo,er,et,ec,_=e.step(a)
                ro,rr,rt,rc,_=ref.step(a)
                assert np.array_equal(eo,ro) and (er,et,ec)==(rr,rt,rc)
                if et or ec:break
            t=pr.traced()
            assert t[:,:2].max()>0
        # A pure rotation about a stationary contact has zero tangential speed.
        j=np.array([[1.,0.,-0.1],[0.,0.,0.],[0.,1.,0.]])
        assert tangential(j,[.2,1.,2.],np.array([0.,0.,1.]))<1e-10
        assert abs(tangential(j,[.7,0.,2.],np.array([0.,0.,1.]))-.5)<1e-10
        print('Probe parity, positive loading, contact speed checks passed.',flush=True)

