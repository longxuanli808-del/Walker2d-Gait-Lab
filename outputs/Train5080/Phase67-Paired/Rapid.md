# Phase 7 | Rapid short steps

Training seed 710002 · 12,000,000 transitions per arm · 20 matched evaluation starts with 10 per command order.

U kept the repaired reward. C received current feedback. H added chronological repair history. F received the same history under structured headings.

| Arm | Blind label | Walk /20 | Falls | Walk + speed /20 | Joint /20 | Slow-first /10 | Fast-first /10 | Events / scored walks | Missing | MAE (m/s) | Gap (m/s) | Repair | Overall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| U | Rapid-2 | 20 | 0 | 0 | 0 | 0 | 0 | 0/20 (0.0%) | 0 | 0.1780 | 0.0136 | maintained | Hold |
| C | Rapid-4 | 19 | 1 | 19 | 19 | 9 | 10 | 0/19 (0.0%) | 0 | 0.0986 | 0.2020 | maintained | Pass |
| H | Rapid-3 | 19 | 1 | 19 | 19 | 9 | 10 | 0/19 (0.0%) | 0 | 0.0986 | 0.2020 | maintained | Pass |
| F | Rapid-1 | 19 | 1 | 19 | 19 | 9 | 10 | 0/19 (0.0%) | 0 | 0.0986 | 0.2020 | maintained | Pass |

Speed means cover valid walks. A joint success requires valid gait, no target fault, MAE at most 0.15 m/s and a fast-minus-slow response of at least 0.15 m/s. The order columns count joint successes. Other symptoms are descriptive.

A pass requires 16 joint successes and maintenance of the repair. Fewer than 16 valid walks or incomplete fault measurements make recurrence unassessable. An event rate of at most 10% indicates maintenance. At least 30% indicates recurrence. Intermediate rates are ambiguous.

## Paired comparisons

Events use only starts with measurable walks in both arms. Joint gains and losses compare the first arm with the second across all 20 starts.

| Contrast | Scored in both | First events | Second events | Avoided | Added | Joint gains | Joint losses |
|---|---:|---:|---:|---:|---:|---:|---:|
| F vs C | 19 | 0 | 0 | 0 | 0 | 0 | 0 |
| F vs H | 19 | 0 | 0 | 0 | 0 | 0 | 0 |
| C vs U | 19 | 0 | 0 | 0 | 0 | 19 | 0 |

## Interpretation

- F vs C — The reference had no events on the shared walks, leaving no reduction to measure.
- F vs H — The reference had no events on the shared walks, leaving no reduction to measure.
- C vs U — The reference had no events on the shared walks, leaving no reduction to measure.
- C and H shared identical final policy weights, identical trajectory files, identical trial records. Treat these outcomes as dependent evidence.
- C and F shared identical final policy weights, identical trajectory files, identical trial records. Treat these outcomes as dependent evidence.
- H and F shared identical final policy weights, identical trajectory files, identical trial records. Treat these outcomes as dependent evidence.

This case uses one training seed. The paired starts measure variation in initial conditions. They cannot establish robustness to different training seeds.
