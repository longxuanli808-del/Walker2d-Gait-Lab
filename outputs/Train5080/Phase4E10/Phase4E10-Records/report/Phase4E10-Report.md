# Walker2d | Heel lowering and the return of rapid short steps

Phase 4E.10 · done · 16/16 evaluation sets available · training seed 47401

The shared source (+0) is the Phase 4E.7 C model at 8 million steps. In Phase 4E.9 each branch trained for 2 million more steps. This extension resumes each branch at its own +2M checkpoint and adds 8 million steps to reach +10M. Added steps always count from the shared source.

U keeps the C reward. H retains the heel-lowering term added in Phase 4E.9, including a bonus for two consecutive low samples under load. Both retain the rapid-step reward.

## Primary endpoint on held-out starts

**Toe screen for H at +10,000,000 steps** · Failed (toe-support rate above the 10% limit). H passed the walking checks on 18 of 20 starts.
Among 17 matched walks, 17 showed persistent toe support before training and 17 after. Toe support resolved in 0 and appeared in 0 previously unaffected walks.
Rapid short steps returned in 0/17 initially clear matches.

No matched walk met the criteria for both prior freedom from rapid short steps and toe correction. Recurrence after successful correction could not be assessed.

Of 13 walks matched directly between U and H at +10 million steps, 13 in U and 13 in H showed persistent toe support. Rapid short steps occurred in 0 in U and 0 in H. Mean heel clearance changed by -3.28 cm in H relative to U.

Every walk in the direct U and H comparison still showed persistent toe support.

13 of 20 starts qualified for all three models with a speed range of at most 0.20 m/s. Persistent toe support occurred in 13/13 for U and 13/13 for H. Rapid short steps returned in 0/13 for U and 0/13 for H among initially clear matches.

## Secondary comparison within each branch

These pairs isolate changes during the additional 8 million steps. Both budgets use the same new held-out starts. The earlier Phase 4E.9 evaluation used different starts.

| Fit | Matches | Toe at +2M | Toe at +10M | Resolved | New toe cases | Heel change (cm) | Rapid returns | Returns after toe correction | New hard landings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| U | 13/20 | 13/13 | 13/13 | 0/13 | — | -0.58 | 0/13 | — | 0/13 |
| H | 16/20 | 16/16 | 16/16 | 0/16 | — | -2.47 | 0/16 | — | 0/16 |

Resolved cases start with toe support at +2M. New cases start without it. Heel change is +10M minus +2M. Rapid returns count only walks without rapid short steps at +2M. A dash means there were no eligible pairs.

## Held-out results by budget

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| U | +2,000,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +2,000,000 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +10,000,000 | 14/20 | 14/20 | 14/14 | 14/14 | 14/14 | 0/14 | 0/20 |
| H | +10,000,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 16.71 | 58.41 | 100.00 | 100.00 | 1.35 | 3.40 | 35.87 |
| U | +2,000,000 | 16.22 | 56.34 | 99.15 | 98.64 | 1.35 | 3.45 | 35.76 |
| H | +2,000,000 | 14.85 | 49.86 | 100.00 | 100.00 | 1.30 | 3.52 | 33.15 |
| U | +10,000,000 | 15.66 | 54.28 | 100.00 | 100.00 | 1.36 | 3.45 | 37.06 |
| H | +10,000,000 | 12.38 | 40.93 | 100.00 | 100.00 | 1.29 | 3.27 | 37.44 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| U | +2,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |
| H | +2,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |
| U | +10,000,000 | 14 | 14/14 | 14/14 | 0/14 | — | 0/14 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |
| H | +10,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |

## Development checkpoints

These checkpoints describe the training trajectory. Only the held-out source to H comparison at +10 million steps is primary.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +2,000,000 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| H | +2,000,000 | 15/20 | 15/20 | 15/15 | 15/15 | 15/15 | 0/15 | 0/20 |
| U | +4,000,000 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| H | +4,000,000 | 17/20 | 17/20 | 17/17 | 17/17 | 17/17 | 0/17 | 0/20 |
| U | +6,000,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +6,000,000 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 |
| U | +8,000,000 | 18/20 | 18/20 | 18/18 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +8,000,000 | 19/20 | 19/20 | 19/19 | 19/19 | 19/19 | 0/19 | 0/20 |
| U | +10,000,000 | 16/20 | 16/20 | 16/16 | 16/16 | 16/16 | 0/16 | 0/20 |
| H | +10,000,000 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +0 | 16.71 | 58.40 | 100.00 | 100.00 | 1.35 | 3.40 | 35.91 |
| U | +2,000,000 | 16.25 | 56.42 | 99.60 | 99.12 | 1.35 | 3.47 | 35.79 |
| H | +2,000,000 | 14.87 | 49.95 | 100.00 | 100.00 | 1.30 | 3.52 | 33.27 |
| U | +4,000,000 | 15.98 | 55.52 | 100.00 | 100.00 | 1.34 | 3.49 | 36.22 |
| H | +4,000,000 | 14.05 | 47.36 | 100.00 | 100.00 | 1.29 | 3.35 | 36.88 |
| U | +6,000,000 | 15.74 | 54.55 | 100.00 | 100.00 | 1.33 | 3.51 | 35.50 |
| H | +6,000,000 | 13.52 | 45.49 | 100.00 | 100.00 | 1.29 | 3.29 | 37.71 |
| U | +8,000,000 | 15.70 | 54.45 | 100.00 | 100.00 | 1.33 | 3.57 | 34.80 |
| H | +8,000,000 | 13.05 | 43.73 | 100.00 | 100.00 | 1.29 | 3.30 | 37.55 |
| U | +10,000,000 | 15.66 | 54.30 | 100.00 | 100.00 | 1.36 | 3.45 | 37.09 |
| H | +10,000,000 | 12.40 | 41.00 | 100.00 | 100.00 | 1.29 | 3.27 | 37.50 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| U | +2,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +2,000,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |
| U | +4,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +4,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| U | +6,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +6,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |
| U | +8,000,000 | 15 | 15/15 | 15/15 | 0/15 | — | 0/15 | Failed (toe-support rate above the 10% limit) |
| H | +8,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| U | +10,000,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (toe-support rate above the 10% limit) |
| H | +10,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |

## Why walks were excluded

| Held-out fit | Added steps | Ended before a full trial | Completed but failed walking checks | Passed |
|---|---:|---:|---:|---:|
| Source | +0 | 1 | 0 | 19 |
| U | +2,000,000 | 2 | 0 | 18 |
| H | +2,000,000 | 3 | 0 | 17 |
| U | +10,000,000 | 6 | 0 | 14 |
| H | +10,000,000 | 2 | 0 | 18 |

Early terminations do not count as corrected walks. The [walk check counts](Phase4E10-Checks.csv) include all 20 starts per row. A trial can miss more than one check.

## Reading the comparisons

- Each branch reloads its own Phase 4E.9 policy, Adam state and normalization statistics. Both reset the environments and random streams. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075. U controls for the extra training at the same learning rate.
- Development starts 481000–481019 are shared with Phase 4E.9. Fresh held-out starts 510000–510019 are common to the source, both +2M policies and both +10M policies. These trials test variation in initial conditions with one training seed. Generalization across training seeds remains untested.
- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.
- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.
- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.
- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires 16 walks per fit, 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.
- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.
- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.
- In the pairs file, left and left_steps identify the earlier model or the U comparator. The arm and added_steps columns identify the right model. Source columns refer to the left model and changes are right minus left. The U to H comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.

[Summary](Phase4E10-Summary.csv) · [Matched comparisons](Phase4E10-Pairs.csv) · [Episodes](Phase4E10-Episodes.csv)
