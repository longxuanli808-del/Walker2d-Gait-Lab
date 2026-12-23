# Phase 6 · Rapid short steps · B, C and D

B and C each passed 24 of 40 trials. B had the same pass count in both orders. C passed every slow-first start and four fast-first starts. D passed 18 of 40 trials. None reached the required 16 of 20 on the original panel.

## Decisions and paired outcomes

| Policy | Original /20 | Swapped /20 | Slow first /20 | Fast first /20 | Total /40 | Both orders /20 | Slow first only | Fast first only | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 14 | 10 | 12 | 12 | 24 | 9 | 3 | 3 | 5 |
| C | 12 | 12 | 20 | 4 | 24 | 4 | 16 | 0 | 0 |
| D | 10 | 8 | 13 | 5 | 18 | 4 | 9 | 1 | 6 |

The original 20 trials determine the decision. Reversing the commands reuses the same starts for diagnosis. The last four columns count matched starts. Each start appears once per order for each policy.

## Missed criteria across both orders

- B · 15 High MAE, 1 High MAE + Low gap. Valid walks 40/40.
- C · 16 Low gap. Valid walks 40/40.
- D · 15 Low gap, 5 High MAE, 2 Fall. Valid walks 38/40.

## Results by command order

| Group | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B · slow first | 12/20 | 20/20 | 0/20 | 1.3298 | 1.5163 | 0.1865 | 0.1497 | 1.3527 | 1.3069 | 20/20 | 0/20 |
| C · slow first | 20/20 | 20/20 | 0/20 | 1.3240 | 1.4990 | 0.1750 | 0.1192 | 1.3261 | 1.3219 | 20/20 | 0/20 |
| D · slow first | 13/20 | 19/20 | 0/19 | 1.3284 | 1.5102 | 0.1818 | 0.1397 | 1.3403 | 1.3165 | 19/19 | 0/19 |
| B · fast first | 12/20 | 20/20 | 0/20 | 1.3872 | 1.5734 | 0.1862 | 0.1497 | 1.4638 | 1.3106 | 20/20 | 0/20 |
| C · fast first | 4/20 | 20/20 | 0/20 | 1.3549 | 1.4941 | 0.1393 | 0.1117 | 1.3848 | 1.3249 | 20/20 | 0/20 |
| D · fast first | 5/20 | 19/20 | 0/19 | 1.3848 | 1.5297 | 0.1449 | 0.1319 | 1.4492 | 1.3204 | 19/19 | 0/19 |

## Results by evaluation panel

| Group | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B · Original | 14/20 | 20/20 | 0/20 | 1.3559 | 1.5460 | 0.1901 | 0.1478 | 1.4000 | 1.3117 | 20/20 | 0/20 |
| B · Swapped | 10/20 | 20/20 | 0/20 | 1.3611 | 1.5437 | 0.1826 | 0.1516 | 1.4165 | 1.3057 | 20/20 | 0/20 |
| C · Original | 12/20 | 20/20 | 0/20 | 1.3385 | 1.4961 | 0.1576 | 0.1150 | 1.3545 | 1.3224 | 20/20 | 0/20 |
| C · Swapped | 12/20 | 20/20 | 0/20 | 1.3404 | 1.4970 | 0.1567 | 0.1160 | 1.3564 | 1.3243 | 20/20 | 0/20 |
| D · Original | 10/20 | 19/20 | 0/19 | 1.3539 | 1.5187 | 0.1649 | 0.1318 | 1.3896 | 1.3182 | 19/19 | 0/19 |
| D · Swapped | 8/20 | 19/20 | 0/19 | 1.3593 | 1.5212 | 0.1619 | 0.1398 | 1.3999 | 1.3187 | 19/19 | 0/19 |

Speeds, gaps and mean absolute errors (MAE) are in m/s and use valid walks. Slow 1st s and Slow 2nd s split the two seconds of the slow command. Rapid, Flight and Toe count flagged valid walks. Only Rapid enters the decision.

## Evaluation design

The frozen policies used the same Rapid-V2 starting point at 10M steps, followed by 2M steps each with seed 710002. Initial weights, normalization, optimizer state, first rollouts and evaluation initial states matched. B and C used slow overspeed discount slopes of 1.25 and 1.50 with a 50% cap. D retained C’s slope and added a first-second fast-to-slow tracking bonus.

Each 8 s trial began and ended at 1.30 m/s. The middle two blocks targeted 1.10 and 1.50 m/s in opposite orders. A pass requires valid gait, no rapid short steps, MAE ≤ 0.15 and a speed gap ≥ 0.15 in that trial. The original panel requires 16 joint passes, complete measurements and at most 10% Rapid flags among valid walks.

Command order changes both the preceding speed and the time of the slow block. These fixed-seed development results do not establish variability across training runs.

[All 120 trial records](Trials.csv) · [B vs C](../Phase6-Rapid-C/Results.md) · [C vs D](../Phase6-Rapid-D-Order/Results.md)
