"""T2 adds a gradual, load-dependent heel reward to the fixed cadence1 walk.

Sample the first substep of each control interval on a scratch MuJoCo state.
The online 125 Hz stance estimate is used only for training. The independent
evaluation still uses its own 500 Hz force trace and two-sample heel test.
"""
from collections import deque
import math

import mujoco as mj
import numpy as np

from base_reward import TARGET, Walk as Baseline, unit


RAMP = 2_000_000
HOLD = 4
STANCE_CAP = .60


def strength(collected, t):
    # Match the first 50 steps of every episode, including PPO's first rollout.
    return unit(collected / RAMP) * unit((t - 50) / 75.)


def quality(tilt, knee, pitch):
    # Same tolerances for torso lean, knee flexion and foot pitch as T1.
    return (unit(1. - max(0., abs(tilt) - .16) / .25)
            * unit(1. - max(0., abs(knee) - .65) / .65)
            * unit(1. - max(0., abs(pitch) - .22) / .70))


class Stance:
    def __init__(self):
        self.recent = deque(maxlen=HOLD)
        self.gap = self.count = 0
        self.best = 0.
        self.started = False

    def sample(self, loaded, height, gate, safe):
        """Return dense shaping and the one-off completion credit separately."""
        if not loaded:
            self.recent.clear()
            self.gap += 1
            if self.gap == 5:
                # Ignore the first partial stance. Discount brief support and
                # cap credit at one fifth of T1's maximum per completed stance.
                score = STANCE_CAP * self.best * unit(self.count / 24.) if self.started else 0.
                self.count, self.best, self.started = 0, 0., True
                return 0., score
            return 0., 0.

        self.gap = 0
        self.count += 1
        self.recent.append((height, gate))
        stable = 0.
        if len(self.recent) == HOLD:
            # All four consecutive loaded bins must be low and well controlled.
            high = max(h for h, _ in self.recent)
            weak = min(g for _, g in self.recent)
            stable = weak * unit((.095 - high) / .075)
            self.best = max(self.best, stable)

        # Retain a gradient for high heels. After stable lowering, ease the
        # penalty for lifting the heel again during push-off within this stance.
        raised = unit((height - .02) / .18)
        dense = .25 * stable - .35 * raised * (1. - .75 * self.best) - .07 * (1. - safe)
        return dense, 0.


class Walk(Baseline):
    def __init__(self, env, arm='heel2', collected=0, n_envs=128):
        if arm != 'heel2' or collected < 0 or n_envs < 1:
            raise ValueError('Expected heel2, nonnegative progress and positive vector width')
        super().__init__(env, 'cadence1')
        self.collected, self.n_envs = collected, n_envs
        model = self.g.model
        self.probe = mj.MjData(model)
        self.which = mj.mjtState.mjSTATE_INTEGRATION
        self.state_copy = np.empty(mj.mj_stateSize(model, self.which))
        assert self.g.frame_skip == 4

    def reset(self, **kwargs):
        self.stances = [Stance(), Stance()]
        return super().reset(**kwargs)

    def _loads(self, action):
        model, probe = self.g.model, self.probe
        mj.mj_getState(model, self.g.data, self.state_copy, self.which)
        mj.mj_setState(model, probe, self.state_copy, self.which)
        probe.ctrl[:] = action
        mj.mj_forward(model, probe)
        floor, rf, lf = self.ids
        load = [0., 0.]
        for i in range(probe.ncon):
            contact = probe.contact[i]
            if contact.efc_address < 0:
                continue
            if contact.geom1 == floor:
                obj = contact.geom2
            elif contact.geom2 == floor:
                obj = contact.geom1
            else:
                continue
            if obj == rf or obj == lf:
                mj.mj_contactForce(model, probe, i, self.buf)
                load[int(obj == lf)] += max(0., float(self.buf[0]))
        return load

    def step(self, action):
        before = self.collected
        loads = self._loads(action) if self.t >= 50 else None
        obs, base, term, trunc, info = super().step(action)
        # Each synchronized vector step contributes the full PPO vector width,
        # across all workers. This counter survives resets and includes warmup.
        self.collected += self.n_envs
        if loads is None:
            return obs, base, term, trunc, info
        progress = unit(self.vel / TARGET)
        q = self.probe.qpos
        shape = completed = 0.
        contacts = 0
        for i, leg in enumerate(self.stances):
            loaded = loads[i] >= .05 * self.weight
            heel = float(self.probe.xanchor[self.ankle[i], 2]) - .06
            j = 3 + 3 * i
            pitch = q[2] - q[j] - q[j+1] - q[j+2]
            safe = quality(q[2], q[j+1], pitch)
            dense, bonus = leg.sample(loaded, heel, progress * safe, safe)
            shape += dense
            contacts += int(loaded)
            completed += bonus
        delta = strength(before, self.t) * (shape / max(1, contacts) + completed)
        return obs, float(base + delta), term, trunc, info


def _reward_checks():
    def run(heights, gate=1., initial=False):
        leg = Stance()
        if not initial:
            for _ in range(5):
                assert leg.sample(False, None, 0., 1.) == (0., 0.)
        values = []
        for h in heights + [None] * 4:
            dense, bonus = leg.sample(h is not None, h, gate, 1.)
            assert bonus == 0.
            values.append(dense)
        dense, score = leg.sample(False, None, 0., 1.)
        assert dense == 0. and leg.sample(False, None, 0., 1.) == (0., 0.)
        return values[:-4], score

    low, high = [.01] * 24, [.16] * 24
    values, score = run(low)
    assert values[:3] == [0.] * 3 and values[3] == .25
    assert score == STANCE_CAP == run(low * 8)[1]
    assert 0. < run(low[:4])[1] < score
    assert run(low, initial=True)[1] == run(low, gate=0.)[1] == 0.
    assert run(high)[1] == run(low[:3] + high)[1] == 0.
    assert run(low[:3] + [None] + low[:3])[1] == 0.
    assert run(high)[0][-1] < run(low + high)[0][-1] < 0.
    assert run(high)[0][-1] < run([.08] * 24)[0][-1] < values[-1]
    assert quality(0., .15, 0.) == 1.
    assert quality(.5, .15, 0.) == quality(0., 1.5, 0.) == quality(0., 0., -1.) == 0.
    assert strength(0, 125) == strength(RAMP, 50) == 0.
    assert strength(RAMP // 2, 125) == .5 and strength(RAMP, 125) == strength(2 * RAMP, 125) == 1.


def selftest():
    import gymnasium as gym
    _reward_checks()
    task = 'Walker2d-v5'
    with (Walk(gym.make(task)) as changed,
          Walk(gym.make(task), collected=RAMP) as resumed,
          Baseline(gym.make(task), 'cadence1') as base):
        rng = np.random.default_rng(733)
        steps, active = 0, False
        for seed in (311, 312):
            initial, _ = base.reset(seed=seed)
            for env in (changed, resumed):
                obs, _ = env.reset(seed=seed)
                assert np.array_equal(obs, initial)
            assert changed.collected == steps * 128 and resumed.collected == RAMP + steps * 128
            for i in range(150):
                action = rng.uniform(-.05, .05, 6).astype('f')
                before = changed.collected
                a, r, end, trunc, _ = changed.step(action.copy())
                c, v, stop, cut, _ = resumed.step(action.copy())
                b, u, done, timeout, _ = base.step(action)
                steps += 1
                assert changed.collected == steps * 128 and resumed.collected == RAMP + steps * 128
                assert np.array_equal(a, b) and np.array_equal(c, b)
                for env in (changed, resumed):
                    assert np.array_equal(env.g.data.qpos, base.g.data.qpos)
                    assert np.array_equal(env.g.data.qvel, base.g.data.qvel)
                assert (end, trunc) == (stop, cut) == (done, timeout)
                assert math.isfinite(r) and math.isfinite(v)
                if i < 50:
                    assert r == v == u
                else:
                    active |= v != u
                    assert abs((r - u) - (v - u) * before / RAMP) < 1e-10
                if done or timeout:
                    break
        assert active, 'Parity test did not observe loaded shaping'
    print('T2 stable heel, stance cap, global ramp, reset and trajectory parity passed.', flush=True)


if __name__ == '__main__':
    selftest()
