"""Phase 6 V2 command-dependent reward references for the two diagnostic fits."""
from math import exp, sqrt

REFERENCE = 1.30
SWITCH_STEPS = 50  # 400 ms at 125 Hz


class Gait:
    def __init__(self):
        self.scale = 1.
        self.direction = None
        self.relax_until = 0
        self.width = .11

    def update(self, tick, target):
        # During the initial ramp the target drifts within each cue. Only a
        # change of cue (slow, neutral, fast) opens a new transition window.
        direction = 1 if target > REFERENCE else -1 if target < REFERENCE else 0
        if self.direction is not None and direction != self.direction:
            self.relax_until = tick + SWITCH_STEPS
        self.direction = direction
        self.width = .22 if tick < self.relax_until else .11
        self.scale = sqrt(target / REFERENCE)

    def coverage_credit(self, interval, lead):
        # Map metres and control ticks into the 1.30 m/s reference frame.
        length = lead / self.scale
        ticks = interval * self.scale
        coverage = min(1., ticks/46.) * min(1., length/.36)
        smooth = exp(-((length-.40)/.16)**2)
        return .22 + coverage * (1.30 + .65*smooth)
