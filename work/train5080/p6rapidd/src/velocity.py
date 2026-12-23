"""Rapid D. A short tracking bonus after a fast-to-slow cue."""
from collections import deque


def settings(track, variant, edit):
    from speed_task import validate
    validate(edit)
    if track != 'Rapid' or variant not in ('C', 'D') or edit != dict(speed_weight=1., motion_weight=0.):
        raise ValueError('Expected a Rapid continuation with the V2 command schedule')
    return dict(variant=variant, enabled=True, command_gain=1., dynamic_gait=True,
                eval_command_gain=1.25, activate_after_steps=4_000_000,
                slow_weight=3., fast_weight=2., window=25,
                discount_slope=1.50, discount_cap=.50,
                brake_steps=125, brake_weight=.60 if variant == 'D' else 0., brake_band=.40)


def wrap(env, edit, *, track, variant, collected=0, n_envs=1):
    import gymnasium as gym
    import speed_task

    cfg = settings(track, variant, edit)
    command = speed_task.wrap(env, edit, collected=collected, n_envs=n_envs)

    class Adjusted(gym.Wrapper):
        def reset(self, **kwargs):
            self.starts = deque(maxlen=cfg['window'])
            self.block_command = None
            self.brake_until = 0
            return self.env.reset(**kwargs)

        def step(self, action):
            # Count global transitions across the V2 checkpoint boundary.
            cmd = speed_task.target(self.env.t, self.env.order)
            active = self.env.collected >= cfg['activate_after_steps']
            if cmd != self.block_command:
                self.brake_until = (self.env.t + cfg['brake_steps']
                                    if self.block_command == 1.50 and cmd == 1.10 else 0)
                self.starts.clear()
                self.block_command = cmd
            if active and cmd in (1.10, 1.50):
                self.starts.append(float(self.unwrapped.data.qpos[0]))
            eligible = (active and self.env.t < self.brake_until and
                        len(self.starts) == cfg['window'] and cfg['brake_weight'] > 0.)
            obs, reward, terminated, truncated, info = self.env.step(action)
            penalty = discount = 0.
            if len(self.starts) == cfg['window']:
                mean = (float(self.unwrapped.data.qpos[0]) - self.starts[0]) * (speed_task.HZ / cfg['window'])
                error = mean - cmd if cmd == 1.10 else cmd - mean
                weight = cfg['slow_weight'] if cmd == 1.10 else cfg['fast_weight']
                penalty = weight * max(0., error)
                if cmd == 1.10 and error > 0. and cfg['discount_slope']:
                    # Only reduce this action's paid bonus. Leave Landing's stored state intact.
                    fraction = min(cfg['discount_cap'], cfg['discount_slope'] * error)
                    discount = fraction * info['placement_credit']
            # Score the current command only. Slowing below the target loses credit.
            bonus = cfg['brake_weight'] * max(0., 1. - abs(mean - cmd) / cfg['brake_band']) if eligible else 0.
            info['brake_eligible'] = eligible
            info['brake_bonus'] = bonus
            info['speed_penalty'] = penalty
            info['placement_discount'] = discount
            return obs, reward - penalty - discount + bonus, terminated, truncated, info

    return Adjusted(command)
