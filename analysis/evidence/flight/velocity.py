"""Phase 6 control, speed editing and independent timing interventions."""
from collections import deque
from math import exp

VARIANTS = {"Rapid": ("Slow", "Switch"), "Toe": ("Start", "Fast"),
            "Flight": ("Original", "Adapt")}


def settings(track, variant, edit):
    from speed_task import U, validate
    validate(edit)
    if variant not in VARIANTS.get(track, ()):
        raise ValueError(f"Unexpected speed trial: {(track, variant)!r}")
    if variant == "Original" and edit != U:
        raise ValueError("Original uses both costs at zero")
    if track != "Flight" and edit != dict(speed_weight=1., motion_weight=0.):
        raise ValueError("Diagnostic cases hold the prior editor input fixed")
    enabled = track != "Flight" or edit["speed_weight"] > 0
    cfg = dict(variant=variant, enabled=enabled, command_gain=1.,
               eval_command_gain={"Rapid": 1.25, "Toe": 2., "Flight": 1.}[track],
               activate_after_steps=(4_000_000 if track == "Rapid" else 2_000_000)
               if enabled else None)
    if track == "Rapid":
        cfg.update(slow_weight=3. if variant == "Slow" else 2., fast_weight=2.,
                   transition_weight=3. if variant == "Switch" else None,
                   transition_steps=125, window=25)
    elif track == "Toe":
        cfg.update(skip_steps=250, extra_tracking=.5,
                   extra_fast=.5 if variant == "Fast" else 0.)
    else:
        cfg.update(extra_tracking=.5 * edit["speed_weight"])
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
            if track == "Rapid":
                # Require 25 displacements entirely within one non-neutral block.
                penalty = 0.
                if len(self.starts) == cfg["window"]:
                    mean = (float(self.unwrapped.data.qpos[0]) - self.starts[0]) * (speed_task.HZ / cfg["window"])
                    error = mean - cmd if cmd == 1.10 else cmd - mean
                    weight = cfg["slow_weight"] if cmd == 1.10 else cfg["fast_weight"]
                    if cfg["transition_weight"] is not None and t % 250 < cfg["transition_steps"]:
                        weight = cfg["transition_weight"]
                    penalty = weight * max(0., error)
            else:
                # The inherited walk updates its filtered velocity during step().
                cost = tracking_cost(abs(env.vel - info["tracking_target_m_s"]))
                weight = cfg["extra_tracking"]
                if track == "Toe" and info["command_m_s"] == 1.50:
                    weight += cfg["extra_fast"]
                penalty = weight * cost
            info["speed_penalty"] = penalty
            return obs, reward - penalty, terminated, truncated, info

    return Adjusted(command)
