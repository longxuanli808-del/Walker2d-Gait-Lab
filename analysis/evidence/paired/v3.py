"""R1-V3: extend the frozen R1 reward, retaining the exact physical step."""
from gait_reward import Walk as Original, mj, unit
from placement import Landing


class Walk(Original):
    def __init__(self, env, arm):
        assert arm in ("cadence1", "cadence3")
        super().__init__(env, "cadence1")
        self.add_placement = arm == "cadence3"

    def reset(self, **kwargs):
        self.landing = Landing()
        return super().reset(**kwargs)

    def loaded(self, foot):
        # Read contact forces from the final physics substep, without re-solving.
        floor, target = self.ids[0], self.ids[1 + foot]
        normal = 0.
        d = self.g.data
        for i in range(d.ncon):
            c = d.contact[i]
            if c.efc_address < 0:
                continue
            if (c.geom1 == floor and c.geom2 == target) or (c.geom2 == floor and c.geom1 == target):
                mj.mj_contactForce(self.g.model, d, i, self.buf)
                normal += max(0., float(self.buf[0]))
        return normal >= .05 * self.weight

    def step(self, action):
        obs, reward, term, trunc, info = super().step(action)
        credit = 0.
        if self.add_placement:
            # The base reward already enforces swing clearance, minimum gap,
            # foot alternation, touchdown direction and minimum step interval.
            if self.when == self.t:
                self.landing.begin(self.last, self.t, self.last_size, self.gait.scale)
            j = self.landing.pending
            credit = self.landing.sample(self.t, j >= 0 and self.loaded(j), unit(self.vel / self.tracking_target))
            reward += credit
        info['placement_credit'] = float(credit)
        return obs, reward, term, trunc, info
