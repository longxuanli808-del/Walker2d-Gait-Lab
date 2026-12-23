"""Additional distance credit for alternating, weight-bearing footfalls."""

def credit(lead, interval):
    # No additional credit beyond 30 cm. Scale by cycle length to avoid paying
    # more per second for repeated rapid steps than for deliberate strides.
    return 1.75 * min(1., max(0., (lead - .14) / .16)) * min(1., interval / 32.)


class Landing:
    def __init__(self):
        self.previous = -1
        self.time = 0
        self.pending = -1
        self.bonus = 0.

    def begin(self, foot, tick, lead, scale=1.):
        self.pending = foot
        self.start = tick
        # Keep the reference of the touchdown while confirming the load.
        self.scale = scale
        self.lead = lead
        self.count = 0
        self.bonus = 0.

    def sample(self, tick, loaded, progress):
        if self.pending >= 0:
            self.count = self.count + 1 if loaded else 0
            if self.count == 3:
                dt = self.start - self.time
                if self.previous == 1 - self.pending and 14 <= dt <= 85:
                    self.bonus = credit(self.lead/self.scale, dt*self.scale)
                self.previous = self.pending
                self.time = self.start
                self.pending = -1
            elif tick - self.start >= 7:
                self.pending = -1
        value = progress * self.bonus
        self.bonus *= .92
        return value


def selftest():
    assert abs(credit(.30, 32) - 1.75) < 1e-12
    assert abs(credit(.22, 32) - .875) < 1e-12
    assert credit(.14, 32) == 0 < credit(.19, 32) < credit(.24, 32) < credit(.30, 32)
    assert abs(credit(.30, 32) - credit(.70, 32)) < 1e-12
    assert credit(.24, 16) == .5 * credit(.24, 32)
    test = Landing()
    def step(side, tick, contact=True, progress=1.):
        test.begin(side, tick, .24)
        for i in range(2):
            assert test.sample(tick + i, True, progress) == 0.
        return test.sample(tick + 2, contact, progress)
    assert step(0, 32) == step(0, 64) == 0.
    assert step(1, 96, False) == 0.
    for i in range(99, 104):
        assert test.sample(i, False, 1.) == 0.
    assert test.pending == -1
    assert step(0, 128) == 0.
    assert step(1, 160) == credit(.24, 32)
    assert step(0, 192, progress=0.) == 0.
    assert step(1, 320) == 0.
    assert step(0, 352) == credit(.24, 32)
