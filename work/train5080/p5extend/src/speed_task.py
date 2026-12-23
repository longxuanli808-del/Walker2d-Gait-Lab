"""Phase 5 command adapter and independent trace score. No fitting or model calls."""
import json
import math
import random
from collections import deque
from pathlib import Path
from statistics import mean

HZ, STEPS = 125, 1000
SLOW_COMMAND, FAST_COMMAND, WINDOW = 1.10, 1.50, 25
ORDERS = ((1.30, 1.10, 1.50, 1.30), (1.30, 1.50, 1.10, 1.30))
# The reference tracks the command immediately in both continuations.
REFERENCE = 1.30
RAMP_STEPS = 0
LIMITS = {"speed_weight": (0., 1.), "motion_weight": (0., 0.)}
U = dict.fromkeys(LIMITS, 0.)


def tracking_target(command, weight, collected):
    """Use the full target from action zero. Stock evaluation ignores shaping."""
    if weight == 1.:
        return command
    return REFERENCE + weight * (command - REFERENCE)


def tracking_cost(error):
    """2.02 minus the original tracking reward. Exactly zero for perfect tracking."""
    return 1.70 * min(1.8, error / REFERENCE) + .32 * (1. - math.exp(-4. * error**2))


def validate(edit):
    if type(edit) is not dict or set(edit) != set(LIMITS):
        raise ValueError("Expected speed_weight and motion_weight only")
    for k, (lo, hi) in LIMITS.items():
        if type(edit[k]) not in (float, int) or not lo <= edit[k] <= hi:
            raise ValueError("Invalid coefficient " + k)
    return edit.copy()


def target(t, order):
    """Action t, indexed from zero, uses the command in observation t."""
    if order not in (0, 1) or not 0 <= t < STEPS:
        raise ValueError("Invalid schedule or time index")
    return ORDERS[order][t // 250]


def score(x, order, *, full, walk):
    """Use the raw 125 Hz root position, independently of rewards and policy."""
    missing = dict(mae_m_s=None, response_m_s=None, meets_speed=False, succeeds=False)
    if not full:
        return missing
    if len(x) != STEPS+1 or not all(math.isfinite(v) for v in x):
        raise ValueError("Expected 1,001 finite root positions")
    # Non-overlapping 0.2 s windows include all transitions after warm-up.
    pairs = [(target(t, order), (float(x[t+25])-float(x[t]))*5.)
             for t in range(HZ, STEPS, 25)]
    mae = mean(abs(v-u) for u,v in pairs)
    response = mean(v for u,v in pairs if u == 1.50) - mean(v for u,v in pairs if u == 1.10)
    ok = mae <= .15 and response >= .15
    return dict(mae_m_s=mae, response_m_s=response, meets_speed=ok, succeeds=bool(ok and walk))


def wrap(env, edit, *, collected=0, n_envs=1, multiplier=1., speed_penalty_weight=0.):
    """Expose the command for both arms. Stock evaluation leaves rewards untouched."""
    import gymnasium as gym
    import numpy as np
    coef = validate(edit)
    if n_envs <= 0 or collected < 0 or collected % n_envs:
        raise ValueError("Expected a complete vector step at initialization")
    shaped = hasattr(env, "tracking_target")
    if multiplier not in (1., 1.5) or (multiplier != 1. and not shaped):
        raise ValueError("Invalid speed cost multiplier")
    if speed_penalty_weight not in (0., 2.) or (speed_penalty_weight and (not shaped or multiplier != 1.)):
        raise ValueError("Invalid two-sided speed penalty")
    if shaped and coef["speed_weight"] != 1.:
        raise ValueError("Both continuations require the full command target")
    if not shaped and coef["speed_weight"]:
        raise ValueError("Changing the target requires a repaired walking reward")

    class Command(gym.Wrapper):
        def __init__(self, base):
            super().__init__(base)
            obs = base.observation_space
            if obs.shape != (17,) or abs(base.unwrapped.dt - 1/HZ) > 1e-9:
                raise ValueError("Expected stock Walker2d-v5 state and time step")
            self.observation_space = gym.spaces.Box(
                low=np.append(obs.low, 1.10), high=np.append(obs.high, 1.50), dtype=obs.dtype)
            self.rng = random.Random()
            self.t = STEPS
            # Every synchronous environment maintains the same global count.
            self.collected = collected

        def augmented(self, obs):
            # Terminal observations repeat the last legal command.
            return np.append(obs, target(min(self.t, STEPS-1), self.order)).astype(
                self.observation_space.dtype, copy=False)

        def reset(self, *, seed=None, options=None):
            opts = dict(options or {})
            order = opts.pop("speed_order", None)
            if seed is not None:
                self.rng.seed(int(seed) ^ 0x531F)
            self.order = self.rng.randrange(2) if order is None else order
            self.t = 0
            self.starts = deque(maxlen=WINDOW)
            self.block_command = None
            obs, info = self.env.reset(seed=seed, options=opts or None)
            return self.augmented(obs), dict(info, command_m_s=target(0,self.order))

        def step(self, action):
            cmd = target(self.t, self.order)
            goal = tracking_target(cmd, coef["speed_weight"], self.collected)
            if shaped:
                self.env.tracking_target = goal
                # The last 25 raw displacements must all use the same command.
                # Switching directly between slow and fast also clears the buffer.
                if cmd != self.block_command:
                    self.starts.clear()
                    self.block_command = cmd
                if cmd in (SLOW_COMMAND, FAST_COMMAND):
                    self.starts.append(float(self.unwrapped.data.qpos[0]))
            obs, r, terminated, truncated, info = self.env.step(action)
            # The shaped environment updates its low-pass velocity in this step.
            # Preserve the original gait and tracking terms and charge only the
            # incremental loss relative to perfect tracking.
            cost = tracking_cost(abs(self.env.vel - goal)) if shaped else 0.
            adjusted = r if multiplier == 1. else r - (multiplier - 1.) * cost
            speed_mean, penalty = None, 0.
            if len(self.starts) == WINDOW:
                speed_mean = (float(self.unwrapped.data.qpos[0]) - self.starts[0]) * (HZ / WINDOW)
                error = speed_mean - cmd if cmd == SLOW_COMMAND else cmd - speed_mean
                penalty = speed_penalty_weight * max(0., error)
                if penalty:
                    adjusted -= penalty
            self.collected += n_envs
            self.t += 1
            return (self.augmented(obs), adjusted, terminated, truncated,
                    dict(info, command_m_s=cmd, tracking_target_m_s=goal,
                         inherited_reward=float(r), tracking_cost=cost, tracking_multiplier=multiplier,
                         window_mean_m_s=speed_mean, speed_penalty=penalty))
    return Command(env)


def smoke(archive):
    """Replay a genuine archived action sequence on paired native environments."""
    import gymnasium as gym
    import numpy as np
    with np.load(archive, allow_pickle=False) as data:
        actions = data["a96000"].copy()
    if actions.shape != (STEPS,6):
        raise ValueError("Use Phase 3 s101-B-10M.npz")
    for order in (0,1):
        with gym.make("Walker2d-v5") as ref, wrap(gym.make("Walker2d-v5"),U) as task:
            obs,_=task.reset(seed=96000, options={"speed_order":order})
            stock,_=ref.reset(seed=96000)
            assert task.observation_space.shape == (18,)
            assert np.array_equal(obs[:-1],stock)
            for t,a in enumerate(actions):
                assert obs[-1] == target(t,order)
                obs,r,end,limit,info=task.step(a)
                stock,r0,end0,limit0,_=ref.step(a)
                assert info["command_m_s"] == target(t,order)
                assert np.array_equal(obs[:-1],stock)
                assert (r,end,limit)==(r0,end0,limit0)
                assert not end and limit == (t==999)
    print(json.dumps(dict(orders=2, steps_per_order=STEPS, obs=18,
                          native_state_reward_and_done_match=True, model_fitted=False)))


if __name__ == "__main__":
    import sys
    smoke(Path(sys.argv[1]))

