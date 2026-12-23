# Phase 6 · Rapid short steps · Command-order check

**D passed 13/20 slow-first and 5/20 fast-first trials.** C passed 20/20 and 4/20 respectively.

Across 19 matched valid fast-first walks, D changed mean speed in the first second after the switch by +0.0640 m/s relative to C. D was slower in 1/19. The mean change in absolute error during that second was +0.0640 m/s. The mean speed gap changed by +0.0058 m/s.

## Results by command order

| Group | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C · slow first | 20/20 | 20/20 | 0/20 | 1.3240 | 1.4990 | 0.1750 | 0.1192 | 1.3261 | 1.3219 | 20/20 | 0/20 |
| D · slow first | 13/20 | 19/20 | 0/19 | 1.3284 | 1.5102 | 0.1818 | 0.1397 | 1.3403 | 1.3165 | 19/19 | 0/19 |
| C · fast first | 4/20 | 20/20 | 0/20 | 1.3549 | 1.4941 | 0.1393 | 0.1117 | 1.3848 | 1.3249 | 20/20 | 0/20 |
| D · fast first | 5/20 | 19/20 | 0/19 | 1.3848 | 1.5297 | 0.1449 | 0.1319 | 1.4492 | 1.3204 | 19/19 | 0/19 |

Each 8 s trial began and ended at 1.30 m/s. The middle two blocks targeted 1.10 and 1.50 m/s in opposite orders. Speed columns use m/s and valid walks. The slow columns split the two-second slow block. Flight and toe flags are descriptive.

- C · slow first missed trials · none.
- D · slow first missed trials · 3 Low gap, 3 High MAE, 1 Fall.
- C · fast first missed trials · 16 Low gap.
- D · fast first missed trials · 12 Low gap, 2 High MAE, 1 Fall.

## Paired changes

Pass counts include all starts. Signed differences use D minus C for matching starts where both walked.

| Order | C passes | D passes | Both walked | Slow 1st s | Slow 2nd s | Slow mean | Fast mean | Gap | MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Slow first | 20/20 | 13/20 | 19 | +0.0139 | -0.0063 | +0.0038 | +0.0102 | +0.0064 | +0.0200 |
| Fast first | 4/20 | 5/20 | 19 | +0.0640 | -0.0047 | +0.0297 | +0.0355 | +0.0058 | +0.0201 |

- C · 4 passed both orders, 16 only slow first, 0 only fast first, 0 neither.
- D · 4 passed both orders, 9 only slow first, 1 only fast first, 6 neither.

## The same trials grouped by evaluation panel

| Group | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C · Original | 12/20 | 20/20 | 0/20 | 1.3385 | 1.4961 | 0.1576 | 0.1150 | 1.3545 | 1.3224 | 20/20 | 0/20 |
| C · Swapped | 12/20 | 20/20 | 0/20 | 1.3404 | 1.4970 | 0.1567 | 0.1160 | 1.3564 | 1.3243 | 20/20 | 0/20 |
| D · Original | 10/20 | 19/20 | 0/19 | 1.3539 | 1.5187 | 0.1649 | 0.1318 | 1.3896 | 1.3182 | 19/19 | 0/19 |
| D · Swapped | 8/20 | 19/20 | 0/19 | 1.3593 | 1.5212 | 0.1619 | 0.1398 | 1.3999 | 1.3187 | 19/19 | 0/19 |

The original 20 trials determine the primary decision. The 20 reversed trials diagnose order sensitivity. Each policy saw every initial state in both orders. Initial hashes and reset IDs matched across policies and orders. A pass requires valid gait, no rapid short steps, MAE ≤ 0.15 m/s and speed gap ≥ 0.15 m/s.

The same 20 development starts appear throughout. The order changes both the preceding command and the timing of the slow block. These data cannot isolate those two effects or estimate variation across training seeds.

[Paired trials](Trials.csv) · [Primary assessment](../Phase6-Rapid-D/Results.md)
