# Walker2d | Heel lowering and the return of rapid short steps

Phase 4E.8 · done · 12/12 evaluation sets available · training seed 47401

Both branches begin at the Phase 4E.7 C checkpoint after 8 million steps. U continues with unchanged rewards. H adds a reward for lowering the heel during early and middle stance while allowing late heel lift. Added steps are counted from that checkpoint.

## Primary endpoint on held-out starts

**H at +2,000,000 steps** · Failed (toe-support rate above the 10% limit). The intervention passed the walking checks on 18 of 20 starts. Of the 17 walks matched to the source, 17 showed persistent toe support after training.
Rapid short steps returned in 0/17 initially clear matches.

No matched walk met the criteria for both prior freedom from rapid short steps and toe correction. Recurrence after successful correction could not be assessed.

Of 18 walks matched directly between U and H at +2 million steps, 18 in U and 18 in H showed persistent toe support. Rapid short steps occurred in 0 in U and 0 in H. Mean heel clearance changed by -0.48 cm in H relative to U.

Every matched walk in both branches still showed persistent toe support. The small difference in heel height did not translate into a single successful correction. This run remains a failed repair attempt in Phase 4.

17 of 20 starts qualified for all three models with a speed range of at most 0.20 m/s. Persistent toe support occurred in 17/17 for U and 17/17 for H. Rapid short steps returned in 0/17 for U and 0/17 for H among initially clear matches.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| U | +2,000,000 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 |
| H | +2,000,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 16.71 | 58.43 | 100.00 | 100.00 | 1.35 | 3.40 | 35.89 |
| U | +2,000,000 | 16.24 | 56.42 | 100.00 | 100.00 | 1.36 | 3.48 | 35.79 |
| H | +2,000,000 | 15.77 | 54.37 | 100.00 | 100.00 | 1.32 | 3.46 | 35.20 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| U | +2,000,000 | 18 | 18/18 | 18/18 | 0/18 | — | 0/18 | Failed (toe-support rate above the 10% limit) |
| H | +2,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |

## Development checkpoints

These checkpoints describe the training trajectory. Only the held-out source to H comparison at +2 million steps is primary.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +512,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +512,000 | 15/20 | 14/20 | 14/14 | 14/14 | 14/14 | 0/14 | 0/20 |
| U | +1,024,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +1,024,000 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| U | +1,536,000 | 16/20 | 16/20 | 16/16 | 16/16 | 16/16 | 0/16 | 0/20 |
| H | +1,536,000 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +2,000,000 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| H | +2,000,000 | 16/20 | 16/20 | 16/16 | 16/16 | 16/16 | 0/16 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 16.71 | 58.40 | 100.00 | 100.00 | 1.35 | 3.40 | 35.91 |
| U | +512,000 | 16.49 | 57.39 | 99.15 | 99.54 | 1.37 | 3.40 | 36.39 |
| H | +512,000 | 16.28 | 56.48 | 100.00 | 100.00 | 1.34 | 3.35 | 36.54 |
| U | +1,024,000 | 16.30 | 56.56 | 100.00 | 100.00 | 1.36 | 3.43 | 36.14 |
| H | +1,024,000 | 16.10 | 55.72 | 100.00 | 100.00 | 1.33 | 3.41 | 35.69 |
| U | +1,536,000 | 16.31 | 56.67 | 100.00 | 100.00 | 1.36 | 3.45 | 36.09 |
| H | +1,536,000 | 15.85 | 54.63 | 100.00 | 100.00 | 1.32 | 3.43 | 35.32 |
| U | +2,000,000 | 16.25 | 56.42 | 99.60 | 99.12 | 1.35 | 3.47 | 35.79 |
| H | +2,000,000 | 15.76 | 54.29 | 100.00 | 100.00 | 1.32 | 3.46 | 35.12 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| U | +512,000 | 15 | 15/15 | 15/15 | 0/15 | — | 0/15 | Failed (toe-support rate above the 10% limit) |
| H | +512,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (branch walks, toe-support rate above the 10% limit) |
| U | +1,024,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +1,024,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| U | +1,536,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (toe-support rate above the 10% limit) |
| H | +1,536,000 | 15 | 15/15 | 15/15 | 0/15 | — | 0/15 | Failed (toe-support rate above the 10% limit) |
| U | +2,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +2,000,000 | 14 | 14/14 | 14/14 | 0/14 | — | 0/14 | Failed (toe-support rate above the 10% limit) |

## Why walks were excluded

| Held-out fit | Ended before a full trial | Completed but failed walking checks | Passed |
|---|---:|---:|---:|
| Source | 2 | 0 | 18 |
| U | 0 | 0 | 20 |
| H | 2 | 0 | 18 |

Early terminations do not count as corrected walks. The [walk check counts](Phase4E8-Checks.csv) include all 20 starts per row. A trial can miss more than one check.

## Reading the comparisons

- The two branches share the initial policy, Adam state and normalization statistics. Both reset the environments and random streams and reduce the learning rate from 0.0003 to 0.000075. U controls for these changes and the extra training. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075.
- Each fit uses the same 20 initial states within a split. Development starts are 481000–481019 and held-out starts are 482000–482019. These are repeated evaluations of one training seed. They test variation in initial conditions. Generalization across training seeds remains untested.
- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.
- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.
- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.
- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires 16 walks per fit, 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.
- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.
- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.
- In the pairs file, source columns refer to the left model and changes are right minus left. The U to H comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.

[Summary](Phase4E8-Summary.csv) · [Matched comparisons](Phase4E8-Pairs.csv) · [Episodes](Phase4E8-Episodes.csv)
