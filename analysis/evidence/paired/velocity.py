"""Phase 6 control, speed editing and independent timing interventions."""
from collections import deque
from math import exp

def settings(track, variant, edit):
    from speed_task import validate
    validate(edit)
    if track not in ('Rapid','Toe') or variant != 'Paired':
        raise ValueError('Invalid case')
    cfg = dict(variant=variant, enabled=bool(edit['speed_weight']), command_gain=1., dynamic_gait=bool(edit['speed_weight']),
               eval_command_gain={'Rapid':1.25,'Toe':2.}[track],
               activate_after_steps=4_000_000 if track=='Rapid' else 2_000_000)
    if track == 'Rapid':
        cfg.update(slow_weight=3., fast_weight=2., window=25, discount_slope=1.35, discount_cap=.50, discount_after=10_000_000)
    else:
        cfg.update(skip_steps=250, extra_tracking=.5, extra_fast=.5)
    return cfg


def tracking_cost(error):
    """Decrement from perfect tracking in the repaired controller."""
    return 1.70 * min(1.8, error / 1.30) + .32 * (1. - exp(-4. * error**2))


def wrap(env, edit, *, track, variant, collected=0, n_envs=1):
    import gymnasium as gym
    import speed_task

    cfg = settings(track, variant, edit)
    command = speed_task.wrap(env, edit, collected=collected, n_envs=n_envs)
    if not cfg["enabled"]:
        return command

    class Adjusted(gym.Wrapper):
        def reset(self, **kwargs):
            if track == "Rapid":
                self.starts = deque(maxlen=cfg["window"])
                self.block_command = None
            return self.env.reset(**kwargs)

        def step(self, action):
            # The counter belongs to the inner wrapper. It survives episode resets.
            t = self.env.t
            before = self.env.collected
            strength = edit['speed_weight']
            if self.env.collected < cfg["activate_after_steps"]:
                return self.env.step(action)
            if track == "Toe" and t < cfg["skip_steps"]:
                return self.env.step(action)
            if track == "Rapid":
                cmd = speed_task.target(t, self.env.order)
                if cmd != self.block_command:
                    self.starts.clear()
                    self.block_command = cmd
                if cmd in (1.10, 1.50):
                    self.starts.append(float(self.unwrapped.data.qpos[0]))
            obs, reward, terminated, truncated, info = self.env.step(action)
            discount = 0.
            if track == "Rapid":
                # Require 25 displacements entirely within one non-neutral block.
                penalty = 0.
                if len(self.starts) == cfg["window"]:
                    mean = (float(self.unwrapped.data.qpos[0]) - self.starts[0]) * (speed_task.HZ / cfg["window"])
                    error = mean - cmd if cmd == 1.10 else cmd - mean
                    weight = cfg["slow_weight"] if cmd == 1.10 else cfg["fast_weight"]
                    penalty = weight * max(0., error)
                    if before >= cfg['discount_after'] and cmd == 1.10 and error > 0.:
                        discount = strength * min(cfg['discount_cap'], cfg['discount_slope']*error) * info['placement_credit']
                info['placement_discount'] = discount
            else:
                # The inherited walk updates its filtered velocity during step().
                cost = tracking_cost(abs(env.vel - info["tracking_target_m_s"]))
                weight = cfg["extra_tracking"]
                if info["command_m_s"] == 1.50 and env.vel < info["tracking_target_m_s"]:
                    weight += cfg["extra_fast"]
                penalty = weight * cost
            penalty *= strength
            info["speed_penalty"] = penalty
            return obs, reward - penalty - discount, terminated, truncated, info

    return Adjusted(command)
