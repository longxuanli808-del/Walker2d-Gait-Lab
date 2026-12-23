"""Rapid E/F continuation. Keep V2 tracking unchanged in both arms."""
from collections import deque


def settings(track, variant, edit):
    from speed_task import validate
    validate(edit)
    if track != 'Rapid' or variant not in ('E', 'F') or edit != dict(speed_weight=1., motion_weight=0.):
        raise ValueError('Expected a Rapid continuation with the V2 command schedule')
    return dict(variant=variant, enabled=True, command_gain=1., dynamic_gait=True,
                eval_command_gain=1.25, activate_after_steps=4_000_000,
                slow_weight=3., fast_weight=2., window=25,
                discount_slope=1.35 if variant == 'E' else 1.40, discount_cap=.50)


def wrap(env, edit, *, track, variant, collected=0, n_envs=1):
    import gymnasium as gym
    import speed_task

    cfg = settings(track, variant, edit)
    command = speed_task.wrap(env, edit, collected=collected, n_envs=n_envs)

    class Adjusted(gym.Wrapper):
        def reset(self, **kwargs):
            self.starts = deque(maxlen=cfg['window'])
            self.block_command = None
            return self.env.reset(**kwargs)

        def step(self, action):
            # Count global transitions across the V2 checkpoint boundary.
            cmd = speed_task.target(self.env.t, self.env.order)
            active = self.env.collected >= cfg['activate_after_steps']
            if cmd != self.block_command:
                self.starts.clear()
                self.block_command = cmd
            if active and cmd in (1.10, 1.50):
                self.starts.append(float(self.unwrapped.data.qpos[0]))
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
            info['speed_penalty'] = penalty
            info['placement_discount'] = discount
            return obs, reward - penalty - discount, terminated, truncated, info

    return Adjusted(command)
