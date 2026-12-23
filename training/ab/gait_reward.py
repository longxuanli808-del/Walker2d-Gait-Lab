"""The only treatment. Native dynamics, action space, observation and termination are unchanged."""

import math

import gymnasium as gym

TARGET = 1.30


def feet(g):
    return tuple(g.model.geom(name).id for name in ("floor", "foot_geom", "foot_left_geom"))


def touches(data, ids):
    floor, right_id, left_id = ids
    a = b = False
    for c in data.contact:
        other = c.geom2 if c.geom1 == floor else c.geom1 if c.geom2 == floor else -1
        if other == right_id:
            a = True
        if other == left_id:
            b = True
    return a, b


class Walk(gym.Wrapper):
    def __init__(self, env):
        super().__init__(env)
        self.g = env.unwrapped
        self.ids = feet(self.g)
        assert abs(self.g.dt - 0.008) < 1e-9

    def reset(self, **kwargs):
        self.vel = 0.0
        self.previous = 0
        self.support_time = self.air = self.double = self.t = 0
        self.landing = 0.0
        return self.env.reset(**kwargs)

    def step(self, action):
        obs, raw, term, trunc, info = self.env.step(action)
        g = self.g
        self.t += 1
        right, left = touches(g.data, self.ids)
        self.air = 0 if (right or left) else self.air + 1
        self.double = self.double + 1 if right and left else 0
        speed = info["x_velocity"]
        self.vel += 0.10 * (speed - self.vel)
        err = abs(self.vel - TARGET)
        tracking = 1.70 * (1 - min(1.8, err / TARGET)) + 0.32 * math.exp(-4 * err * err)
        tilt = abs(float(g.data.qpos[2]))
        upright_cost = 0.76 * min(1.8, (tilt / 0.39) ** 2)
        instability = 0.14 * min(2.5, float(g.data.qvel[1]) ** 2) + 0.04 * min(
            4.0, float(g.data.qvel[2]) ** 2
        )
        # A single contact transition cannot earn a large pulse. Require a new support
        # foot in front, elapsed support time, and sustained forward progression.
        self.landing *= 0.927
        if right != left:
            who = 1 if right else -1
            since = self.t - self.support_time
            if not self.previous:
                self.previous = who
                self.support_time = self.t
            elif self.previous != who and since >= 20:
                lead = who * (g.data.geom_xpos[self.ids[1], 0] - g.data.geom_xpos[self.ids[2], 0])
                self.landing = (
                    0.68
                    * max(0.0, min(1.0, (lead - 0.06) / 0.26))
                    * max(0.0, min(1.0, self.vel / TARGET))
                )
                self.support_time = self.t
                self.previous = who
        contact = (0.12 if right != left else 0.0) + self.landing
        if self.air:
            contact -= 0.28 + 0.84 * min(1.0, self.air / 11)
        contact -= 0.32 * min(1.0, max(0.0, (self.double - 18) / 25))
        contact -= 0.45 * min(1.0, max(0.0, (self.t - self.support_time - 77) / 50))
        # Preserve stock survival and action terms, replacing only the velocity objective.
        reward = raw - speed + tracking - upright_cost - instability + contact
        return obs, float(reward), term, trunc, info
