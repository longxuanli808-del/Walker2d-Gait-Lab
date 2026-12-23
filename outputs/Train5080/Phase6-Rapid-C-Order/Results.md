# Phase 6 · Rapid-C command order

**Slow then fast passed 20/20. Fast then slow passed 4/20.** Both orders used the same 20 initial states, matched by reset ID and state hash.

The original panel passed 12/20 and the swapped panel passed 12/20. Swapping gained 8 passes and lost 8.

Across matched starts, 4 passed both orders, 16 passed only slow first, 0 passed only fast first, and 0 passed neither.

| Panel | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 12/20 | 20/20 | 0/20 | 1.3385 | 1.4961 | 0.1576 | 0.1150 | 1.3545 | 1.3224 | 20/20 | 0/20 |
| Swapped | 12/20 | 20/20 | 0/20 | 1.3404 | 1.4970 | 0.1567 | 0.1160 | 1.3564 | 1.3243 | 20/20 | 0/20 |
| Slow first | 20/20 | 20/20 | 0/20 | 1.3240 | 1.4990 | 0.1750 | 0.1192 | 1.3261 | 1.3219 | 20/20 | 0/20 |
| Fast first | 4/20 | 20/20 | 0/20 | 1.3549 | 1.4941 | 0.1393 | 0.1117 | 1.3848 | 1.3249 | 20/20 | 0/20 |

The first two rows group by evaluation run. The last two regroup the same 40 trials by command order. Means use valid walks and m/s. The last two slow-speed columns split the two-second slow block. Flight and toe flags are descriptive.

- Original missed trials · 8 Low gap.
- Swapped missed trials · 8 Low gap.
- Slow first missed trials · none.
- Fast first missed trials · 16 Low gap.

Each 8 s trial begins and ends at 1.30 m/s. The two middle blocks target 1.10 and 1.50 m/s in opposite orders. A pass requires a valid walk, no rapid short steps, MAE ≤ 0.15 m/s and speed gap ≥ 0.15 m/s.

This diagnostic reuses the frozen 12M-step C policy and development starts. Order changes both the preceding speed and the timing of each command. These paired results alone cannot isolate the mechanism or measure training-seed variability.

[Paired trials](Trials.csv) · [Original assessment](../Phase6-Rapid-C/Results.md)
