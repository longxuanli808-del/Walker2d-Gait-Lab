"""Phase 6 training adjustments measured from the Phase 4 repair.

The base command wrapper owns the 500k ramp, observation and motion cost.
Phase 5 inference gains are recorded for future use only. No gain is applied
to observations, normalization statistics, training rewards or speed targets.
"""
from collections import deque
from math import exp


def settings(track, enabled):
    """Counts are completed environment transitions, across all workers."""
    if track not in ("Rapid", "Toe", "Flight") or type(enabled) is not bool:
        raise ValueError(f"Unexpected speed trial: {(track, enabled)!r}")
    rapid = track == "Rapid"
    return dict(
        enabled=enabled,
        activate_after_steps=(4_000_000 if rapid else 2_000_000) if enabled else None,
        tracking_multiplier=1.5 if enabled and not rapid else 1.,
        speed_penalty_weight=2. if enabled and rapid else 0.,
        command_gain=1.,
        eval_command_gain={"Rapid": 1.25, "Toe": 2., "Flight": 1.}[track] if enabled else 1.,
    )


def tracking_cost(error):
    """Same decrement from perfect tracking as in Phase 5 B."""
    return 1.70 * min(1.8, error / 1.30) + .32 * (1. - exp(-4. * error**2))


def wrap(env, edit, *, track, enabled, collected=0, n_envs=1):
    """Keep the original command wrapper intact, adding a delayed training cost."""
    import gymnasium as gym
    import speed_task

    cfg = settings(track, enabled)
    command = speed_task.wrap(env, edit, collected=collected, n_envs=n_envs)
    if not enabled:
        return command
    if edit["speed_weight"] != 1. or not hasattr(env, "tracking_target"):
        raise ValueError("Phase 5 adjustments require a full command and a repaired reward")

    class Adjusted(gym.Wrapper):
        def reset(self, **kwargs):
            self.starts = deque(maxlen=25)
            self.block_command = None
            return self.env.reset(**kwargs)

        def step(self, action):
            # The counter belongs to the inner wrapper. It survives episode resets.
            if self.env.collected < cfg["activate_after_steps"]:
                return self.env.step(action)
            if track == "Rapid":
                cmd = speed_task.target(self.env.t, self.env.order)
                if cmd != self.block_command:
                    self.starts.clear()
                    self.block_command = cmd
                if cmd in (1.10, 1.50):
                    self.starts.append(float(self.unwrapped.data.qpos[0]))
            obs, reward, terminated, truncated, info = self.env.step(action)
            if track == "Rapid":
                # Require 25 displacements entirely within one non-neutral block.
                penalty = 0.
                if len(self.starts) == 25:
                    mean = (float(self.unwrapped.data.qpos[0]) - self.starts[0]) * (speed_task.HZ / 25)
                    error = mean - cmd if cmd == 1.10 else cmd - mean
                    penalty = cfg["speed_penalty_weight"] * max(0., error)
            else:
                # The inherited walk updates this filtered velocity during step().
                cost = tracking_cost(abs(env.vel - info["tracking_target_m_s"]))
                penalty = (cfg["tracking_multiplier"] - 1.) * cost
            info["speed_penalty"] = penalty
            return obs, reward - penalty, terminated, truncated, info

    return Adjusted(command)
