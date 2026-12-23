"""Paired Walker2d flight rewards. Only the two airborne costs vary."""
from contextlib import ExitStack

import gymnasium as gym
import mujoco as mj
import numpy as np

import base_reward


AIR_SCALE = 0.75
DOSE = {'flight0': 0.0, 'flight1': 0.50, 'flight2': 0.75}
RAMP_STEPS = 2_000_000


def support_scale(collected):
    """Use the global count immediately before the next synchronous step."""
    return min(1.0, collected / RAMP_STEPS)


class Walk(base_reward.Walk):
    def __init__(self, env, arm, collected=0, n_envs=128):
        if arm not in DOSE:
            raise ValueError(f'Unknown flight arm {arm!r}')
        if collected < 0 or n_envs <= 0 or collected % n_envs:
            raise ValueError('Expected an aligned nonnegative transition count')
        super().__init__(env, 'cadence1')
        self.dose = DOSE[arm]
        # Only episode history resets in base_reward.Walk.reset.
        self.collected = collected
        self.n_envs = n_envs
        if self.dose:
            self.probe = mj.MjData(self.g.model)
            self.which = mj.mjtState.mjSTATE_INTEGRATION
            self.probe_state = np.empty(mj.mj_stateSize(self.g.model, self.which))

    def _unsupported(self, action):
        # Same first-substep force measurement as the previous F1. Solve only
        # on scratch data, leaving live dynamics, controls and observations alone.
        model = self.g.model
        mj.mj_getState(model, self.g.data, self.probe_state, self.which)
        mj.mj_setState(model, self.probe, self.probe_state, self.which)
        self.probe.ctrl[:] = action
        mj.mj_forward(model, self.probe)
        floor, right, left = self.ids
        loads = [0.0, 0.0]
        for i in range(self.probe.ncon):
            c = self.probe.contact[i]
            if c.efc_address < 0:
                continue
            foot = c.geom2 if c.geom1 == floor else c.geom1 if c.geom2 == floor else -1
            if foot == right or foot == left:
                mj.mj_contactForce(model, self.probe, i, self.buf)
                loads[int(foot == left)] += max(0.0, float(self.buf[0]))
        return max(loads) < 0.05 * self.weight

    def step(self, action):
        cost = 0.0
        if self.dose and self._unsupported(action):
            cost = self.dose * support_scale(self.collected)
        obs, reward, term, trunc, info = super().step(action)
        self.collected += self.n_envs
        # Refund a fixed share of the original post-step geometric cost.
        # The force-based cost above is separate and uses the pre-step state.
        if self.air:
            reward += (1.0 - AIR_SCALE) * (0.28 + 0.84 * min(1.0, self.air / 11))
        return obs, float(reward - cost), term, trunc, info


def selftest():
    """Check reward deltas, physics parity, ramp boundaries and reset persistence."""
    assert [support_scale(t) for t in (0, 1_000_000, 2_000_000, 8_000_000)] == [0, .5, 1, 1]
    starts = [('flight0', 0), ('flight1', 0), ('flight1', 999_936),
              ('flight1', 2_000_000), ('flight2', 1_999_872)]
    doses = [0, .50, .50, .50, .75]
    counts = [t for _, t in starts]
    seen = set()
    with ExitStack() as stack:
        ref = stack.enter_context(base_reward.Walk(gym.make('Walker2d-v5'), 'cadence1'))
        envs = [stack.enter_context(Walk(gym.make('Walker2d-v5'), arm, t)) for arm, t in starts]
        for seed in (7501, 7502, 7503):
            initial, _ = ref.reset(seed=seed)
            for e, count in zip(envs, counts):
                assert np.array_equal(e.reset(seed=seed)[0], initial)
                assert e.collected == count and e.air == 0
            rng = np.random.default_rng(seed)
            for _ in range(125):
                action = rng.uniform(-.3, .3, 6).astype(np.float32)
                obs, reward, term, trunc, _ = ref.step(action)
                results = [e.step(action.copy()) for e in envs]
                refund = (.07 + .21 * min(1., ref.air / 11)) if ref.air else 0.
                # Infer the binary charge from the full-dose F1, then verify
                # both doses at every other ramp phase against that same event.
                unsupported = reward + refund - results[3][1] > .25
                if not envs[3].probe.ncon:
                    assert unsupported
                seen.add((bool(ref.air), unsupported))
                for i, (e, result) in enumerate(zip(envs, results)):
                    assert np.array_equal(result[0], obs) and result[2:4] == (term, trunc)
                    assert np.array_equal(e.g.data.qpos, ref.g.data.qpos)
                    assert np.array_equal(e.g.data.qvel, ref.g.data.qvel)
                    scale = min(1., counts[i] / 2_000_000)
                    expected = reward + refund - doses[i] * scale * unsupported
                    assert abs(result[1] - expected) < 1e-10
                    counts[i] += 128
                    assert e.collected == counts[i]
                if term or trunc:
                    break
    assert (True, True) in seen and (False, False) in seen, seen


if __name__ == '__main__':
    selftest()
