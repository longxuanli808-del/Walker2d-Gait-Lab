# Walker2d | Heel lowering and the return of rapid short steps

Phase 4E.9 · done · 12/12 evaluation sets available · training seed 47401

Both branches start from the Phase 4E.7 C checkpoint at 8 million steps. U keeps the C reward. H adds a term that rewards lowering the heel while that foot carries weight, including a bonus for two consecutive low samples. Neither branch changes the rapid-step reward. Added steps count from the shared checkpoint.

## Primary endpoint on held-out starts

**H at +2,000,000 steps** · Failed (fewer than 16 branch walks, toe-support rate above the 10% limit). H passed the walking checks on 15 of 20 starts.
Among 14 matched walks, 14 showed persistent toe support before training and 14 after. Toe support resolved in 0 and appeared in 0 previously unaffected walks.
Rapid short steps returned in 0/14 initially clear matches.

No matched walk met the criteria for both prior freedom from rapid short steps and toe correction. Recurrence after successful correction could not be assessed.

Of 13 walks matched directly between U and H at +2 million steps, 13 in U and 13 in H showed persistent toe support. Rapid short steps occurred in 0 in U and 0 in H. Mean heel clearance changed by -1.40 cm in H relative to U.

Every walk in the direct U and H comparison still showed persistent toe support.

12 of 20 starts qualified for all three models with a speed range of at most 0.20 m/s. Persistent toe support occurred in 12/12 for U and 12/12 for H. Rapid short steps returned in 0/12 for U and 0/12 for H among initially clear matches.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| U | +2,000,000 | 19/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +2,000,000 | 15/20 | 15/20 | 15/15 | 15/15 | 15/15 | 0/15 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 16.72 | 58.44 | 100.00 | 100.00 | 1.36 | 3.40 | 35.93 |
| U | +2,000,000 | 16.24 | 56.41 | 99.11 | 99.11 | 1.35 | 3.46 | 35.81 |
| H | +2,000,000 | 14.83 | 49.74 | 100.00 | 100.00 | 1.30 | 3.53 | 33.06 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| U | +2,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +2,000,000 | 14 | 14/14 | 14/14 | 0/14 | — | 0/14 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |

## Development checkpoints

These checkpoints describe the training trajectory. Only the held-out source to H comparison at +2 million steps is primary.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +512,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +512,000 | 12/20 | 12/20 | 12/12 | 12/12 | 12/12 | 0/12 | 0/20 |
| U | +1,024,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +1,024,000 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +1,536,000 | 16/20 | 16/20 | 16/16 | 16/16 | 16/16 | 0/16 | 0/20 |
| H | +1,536,000 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 |
| U | +2,000,000 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| H | +2,000,000 | 15/20 | 15/20 | 15/15 | 15/15 | 15/15 | 0/15 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 16.71 | 58.40 | 100.00 | 100.00 | 1.35 | 3.40 | 35.91 |
| U | +512,000 | 16.49 | 57.39 | 99.15 | 99.54 | 1.37 | 3.40 | 36.39 |
| H | +512,000 | 16.07 | 55.46 | 100.00 | 100.00 | 1.32 | 3.41 | 35.61 |
| U | +1,024,000 | 16.30 | 56.56 | 100.00 | 100.00 | 1.36 | 3.43 | 36.14 |
| H | +1,024,000 | 15.48 | 52.70 | 100.00 | 100.00 | 1.30 | 3.49 | 33.90 |
| U | +1,536,000 | 16.31 | 56.67 | 100.00 | 100.00 | 1.36 | 3.45 | 36.09 |
| H | +1,536,000 | 15.12 | 51.23 | 100.00 | 100.00 | 1.29 | 3.47 | 33.68 |
| U | +2,000,000 | 16.25 | 56.42 | 99.60 | 99.12 | 1.35 | 3.47 | 35.79 |
| H | +2,000,000 | 14.87 | 49.95 | 100.00 | 100.00 | 1.30 | 3.52 | 33.27 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| U | +512,000 | 15 | 15/15 | 15/15 | 0/15 | — | 0/15 | Failed (toe-support rate above the 10% limit) |
| H | +512,000 | 11 | 11/11 | 11/11 | 0/11 | — | 0/11 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |
| U | +1,024,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +1,024,000 | 15 | 15/15 | 15/15 | 0/15 | — | 0/15 | Failed (toe-support rate above the 10% limit) |
| U | +1,536,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (toe-support rate above the 10% limit) |
| H | +1,536,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |
| U | +2,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +2,000,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |

## Why walks were excluded

| Held-out fit | Ended before a full trial | Completed but failed walking checks | Passed |
|---|---:|---:|---:|
| Source | 2 | 0 | 18 |
| U | 1 | 1 | 18 |
| H | 5 | 0 | 15 |

Early terminations do not count as corrected walks. The [walk check counts](Phase4E9-Checks.csv) include all 20 starts per row. A trial can miss more than one check.

## Reading the comparisons

- The two branches share the initial policy, Adam state and normalization statistics. Both reset the environments and random streams and reduce the learning rate from 0.0003 to 0.000075. U controls for these changes and the extra training. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075.
- The source and both branches use the same starts within each split. Development starts 481000–481019 are shared with Phase 4E.8. New held-out starts 492000–492019 are reserved for the source and the final policies. These trials test variation in initial conditions with one training seed. Generalization across training seeds remains untested.
- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.
- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.
- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.
- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires 16 walks per fit, 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.
- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.
- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.
- In the pairs file, source columns refer to the left model and changes are right minus left. The U to H comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.

[Summary](Phase4E9-Summary.csv) · [Matched comparisons](Phase4E9-Pairs.csv) · [Episodes](Phase4E9-Episodes.csv)
