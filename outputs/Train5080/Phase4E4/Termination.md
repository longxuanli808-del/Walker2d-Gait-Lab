# Episode completion and termination

This secondary check uses the last recorded pose of every primary evaluation, including early terminations. The fitted models are unchanged. Each row summarizes 20 resets of one model at 2M steps. Duration includes all 20 trials. The event denominator includes only trials that pass every walking check. A dash means that no trial qualified for event scoring.

| Seed | Arm | Median time (s) | Reached 8 s | Walking | Rapid short steps / walks | Low z | High z | Angle limit |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 47401 | R0 | 1.064 | 2/20 | 2/20 | 0/2 | 18 | 0 | 0 |
| 47401 | R1 | 1.564 | 0/20 | 0/20 | — | 20 | 0 | 0 |
| 48401 | R0 | 1.088 | 0/20 | 0/20 | — | 20 | 0 | 0 |
| 48401 | R1 | 8.000 | 17/20 | 15/20 | 1/15 | 3 | 0 | 0 |

The installed Walker2d-v5 environment requires root height strictly between 0.8 and 2.0 m and torso angle strictly between −1 and +1 radian. Each control step lasts 0.008 s. A complete trial lasts 1,000 steps. Terminal height and angle flags can overlap. The flags reproduced every recorded termination. They describe how the episode ended. They do not explain what the policy learned or which training setting caused the behavior.

[Terminal states](Termination.csv) · [Walking and event scores](Phase4E4-Episodes.csv) · [Primary report](Phase4E4-Report.md)
