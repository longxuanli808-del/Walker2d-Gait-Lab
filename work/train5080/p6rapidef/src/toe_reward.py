"""T1 adds loaded heel alignment and one bounded score per completed stance.

Use the first physics substep of each 8 ms control interval on a scratch model state.
The offline detector independently filters all 500 Hz force samples. The online
stance boundary is a 125 Hz approximation and does not supply evaluation labels.
"""
import math
import mujoco as mj
import numpy as np
from base_reward import Walk as Baseline, unit


def quality(tilt, knee, pitch):
    # Allow ordinary upright flexion. Limit excessive knee bend and reverse-foot tilt.
    return (unit(1. - max(0.,abs(tilt)-.16)/.25)
            * unit(1. - max(0.,abs(knee)-.65)/.65)
            * unit(1. - max(0.,abs(pitch)-.22)/.70))


class Stance:
    def __init__(self):
        self.gap = self.count = 0
        self.duration = 0.
        self.prev = None
        self.started = False
        self.best = None

    def sample(self, loaded, height, gate, scale=1.):
        if not loaded:
            self.gap += 1
            self.prev = None
            if self.gap == 5:
                # Five unloaded bins separate stances. Exclude an initial partial
                # contact and discount brief taps to discourage rapid cycling.
                score = (self.best*unit(self.duration/24.) if self.started
                         and self.best is not None and self.count >= 3 else 0.)
                self.duration = 0.
                self.count, self.best, self.started = 0, None, True
                return score
            return 0.
        self.gap = 0
        self.count += 1
        # Integrate each loaded bin at its own speed across cue boundaries.
        self.duration += scale
        if self.prev is not None:
            h = max(height, self.prev[0])
            pair_gate = min(gate, self.prev[1])
            # At most one payout, at stance end. Both samples must qualify.
            value = pair_gate * (1.5 * unit((.20-h)/.18) + 1.5 * (h <= .02))
            self.best = value if self.best is None else max(self.best,value)
        self.prev = (height,gate)
        return 0.


def dense(height, gate):
    # The linear part remains sensitive at the baseline's ~16 cm heel height.
    return .45*gate*unit((.095-height)/.075) - .65*unit((height-.02)/.18)


class Walk(Baseline):
    def __init__(self,env,arm):
        assert arm == 'heel1'
        super().__init__(env,'cadence1')
        model = self.g.model
        self.sample_data = mj.MjData(model)
        self.which = mj.mjtState.mjSTATE_INTEGRATION
        self.state_copy = np.empty(mj.mj_stateSize(model,self.which))
        assert self.g.frame_skip == 4

    def reset(self,**kwargs):
        self.stances = [Stance(),Stance()]
        return super().reset(**kwargs)

    def step(self,action):
        # Match the baseline throughout the first 50 steps of each episode.
        if self.t < 50:
            return super().step(action)
        model,probe = self.g.model,self.sample_data
        mj.mj_getState(model,self.g.data,self.state_copy,self.which)
        mj.mj_setState(model,probe,self.state_copy,self.which)
        probe.ctrl[:] = action
        mj.mj_forward(model,probe)
        floor,rf,lf = self.ids
        load = [0.,0.]
        for i in range(probe.ncon):
            contact = probe.contact[i]
            if contact.efc_address < 0:
                continue
            obj = contact.geom2 if contact.geom1 == floor else contact.geom1 if contact.geom2 == floor else -1
            if obj == rf or obj == lf:
                mj.mj_contactForce(model,probe,i,self.buf)
                load[int(obj == lf)] += max(0.,float(self.buf[0]))
        obs,base,term,trunc,info = super().step(action)
        progress = unit(self.vel/self.tracking_target)
        q = probe.qpos
        shape = completed = 0.
        contacts = 0
        for i,leg in enumerate(self.stances):
            loaded = load[i] >= .05*self.weight
            heel = float(probe.xanchor[self.ankle[i],2])-.06
            j = 3+3*i
            # Same pitch convention as the independent offline heel detector.
            pitch = q[2]-q[j]-q[j+1]-q[j+2]
            safe = quality(q[2],q[j+1],pitch)
            gate = progress*safe
            if loaded:
                contacts += 1
                shape += dense(heel,gate) - .14*(1.-safe)
            completed += leg.sample(loaded,heel,gate,self.gait.scale)
        delta = unit((self.t-50)/75.)*(shape/max(1,contacts)+completed)
        return obs,float(base+delta),term,trunc,info


def selftest():
    def run(hs, gate=1.):
        contact = Stance()
        def sample(h):
            return contact.sample(h is not None,h,gate)
        for h in [None]*5 + hs + [None]*4:
            assert sample(h) == 0.
        score = sample(None)
        assert sample(None) == 0.
        return score
    high = [.16]*24
    assert dense(.16,1.) < dense(.08,1.) < dense(.02,1.)
    assert run(high) == run([.01]+high[1:]) < run([.01]*2+high[2:]) == 3.
    assert run([.01]*2) == run([.01]*24,0.) == 0.
    assert run(high[:10]+[.01,None,.01]+high[10:]) == run(high)
    assert quality(0.,.15,0.) == 1.
    assert quality(.5,.15,0.) == quality(0.,1.5,0.) == quality(0.,0.,-1.) == 0.
    from sample import TASK
    import gymnasium as gym
    with Walk(gym.make(TASK),'heel1') as changed, Baseline(gym.make(TASK),'cadence1') as base:
        rng = np.random.default_rng(733)
        for seed in (311,312):
            changed.reset(seed=seed)
            base.reset(seed=seed)
            for i in range(150):
                action = rng.uniform(-.05,.05,6).astype('f')
                a,r,end,trunc,_ = changed.step(action)
                b,u,done,timeout,_ = base.step(action)
                assert np.array_equal(a,b) and end==done and trunc==timeout
                assert math.isfinite(r) and (i>=50 or r==u)
                if end or trunc:
                    break
    print('T1 bounded stance reward, two-sample heel target and physics parity passed.', flush=True)
