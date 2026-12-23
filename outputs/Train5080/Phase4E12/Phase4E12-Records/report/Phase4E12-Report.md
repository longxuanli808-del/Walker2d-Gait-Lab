# Walker2d | Walking stability and heel lowering

Phase 4E.12 · done · 12/12 evaluation sets available · training seed 47401

Both branches started from the V3 policy saved at +18 million steps in Phase 4E.11. Each trained for eight million additional steps. Counts start at the C policy selected at 8 million steps in Phase 4E.7.

The H control switched back to the earlier H reward using V3 weights. V4 adjusted the V3 reward for stability during the first steps and for knee and ankle posture. Both kept the same walking and rapid-step checks. These comparisons assess the combined changes. They cannot isolate individual reward terms or compare with an unchanged V3 continuation.

## Held-out comparison at +26M

**Exploratory continuation.** V3 passed 13/20 development starts at +18M. This falls below the original 16-walk minimum. Even if a branch meets every numerical threshold on the held-out starts, this run cannot establish a validated repair case.

**V4 screen at +26M** · Met numerical screen only. V4 passed walking checks on 16/20 starts. The source passed on 19/20.

On 16 speed-matched walks, persistent toe support changed from 16/16 to 0/16. It resolved on 16 starts and appeared on 0 previously unaffected starts. Mean heel clearance changed by -0.80 cm.

Rapid short steps returned in 0/16 matched walks initially free of rapid short steps.

Among matched walks with toe correction and no rapid short steps at the source, rapid short steps returned in 0/16.

**H control at +26M** · Failed (fewer than 16 branch walks, toe-support rate above the 10% limit). H passed walking checks on 11/20 starts.

Of 7 walks matched directly between H and V4 at +26M, 7 in H and 0 in V4 showed persistent toe support. Rapid short steps occurred in 0 in H and 0 in V4. Mean heel clearance was -0.24 cm in V4 relative to H.

## Walking changes on all 20 starts

| Comparison | Both walked | Only second walked | Only first walked | Neither walked |
|---|---:|---:|---:|---:|
| Source vs H | 10 | 1 | 9 | 0 |
| Source vs V4 | 16 | 0 | 3 | 1 |
| H vs V4 | 7 | 9 | 4 | 0 |

Each comparison includes all starts, regardless of speed. The H vs V4 row compares two alternative rewards from the same V3 source.

## Same starts across all three policies

7/20 held-out starts passed all three walking screens with a speed range of at most 0.20 m/s. Each row below uses this one shared subset.

| Policy | Persistent toe support | Heel (cm) | Rapid steps | Rapid returns | Returns after toe correction | New hard landings |
|---|---:|---:|---:|---:|---:|---:|
| Source | 7/7 | 6.10 | 0/7 | — | — | — |
| H | 7/7 | 5.56 | 0/7 | 0/7 | — | 0/7 |
| V4 | 0/7 | 5.32 | 0/7 | 0/7 | 0/7 | 0/7 |

## Held-out results by budget

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Lowered / stances | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +18,000,000 | 19/20 | 19/20 | 19/19 | 0/373 | 19/19 | 10/19 | 0/19 | 0/20 |
| H | +26,000,000 | 11/20 | 11/20 | 11/11 | 0/220 | 11/11 | 8/11 | 0/11 | 0/20 |
| V4 | +26,000,000 | 16/20 | 16/20 | 0/16 | 274/334 | 16/16 | 0/16 | 0/16 | 16/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps. Lowered stances use the 2 cm threshold. The count pools both feet across passing walks.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +18,000,000 | 6.12 | 19.73 | 100.00 | 100.00 | 1.25 | 2.92 | 41.98 |
| H | +26,000,000 | 5.56 | 17.90 | 100.00 | 100.00 | 1.33 | 3.08 | 41.49 |
| V4 | +26,000,000 | 5.32 | 16.84 | 18.07 | 17.56 | 1.38 | 2.99 | 45.19 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| H | +26,000,000 | 10 | 10/10 | 10/10 | 0/10 | — | 0/10 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |
| V4 | +26,000,000 | 16 | 16/16 | 0/16 | 0/16 | 0/16 | 0/16 | Met numerical screen only |

## Development checkpoints

These checkpoints describe the training trajectory. The held-out endpoint compares the +18M source with the +26M policies on fresh starts.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Lowered / stances | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +18,000,000 | 13/20 | 13/20 | 13/13 | 0/256 | 13/13 | 8/13 | 0/13 | 0/20 |
| H | +20,000,000 | 11/20 | 11/20 | 11/11 | 7/227 | 11/11 | 0/11 | 0/11 | 0/20 |
| V4 | +20,000,000 | 17/20 | 17/20 | 16/17 | 27/344 | 17/17 | 0/17 | 0/17 | 1/20 |
| H | +22,000,000 | 14/20 | 14/20 | 14/14 | 0/284 | 14/14 | 0/14 | 0/14 | 0/20 |
| V4 | +22,000,000 | 15/20 | 14/20 | 2/14 | 113/330 | 13/14 | 0/14 | 0/14 | 12/20 |
| H | +24,000,000 | 18/20 | 18/20 | 18/18 | 0/363 | 18/18 | 11/18 | 0/18 | 0/20 |
| V4 | +24,000,000 | 13/20 | 13/20 | 4/13 | 115/312 | 12/13 | 0/13 | 0/13 | 9/20 |
| H | +26,000,000 | 12/20 | 12/20 | 12/12 | 0/243 | 12/12 | 10/12 | 0/12 | 0/20 |
| V4 | +26,000,000 | 16/20 | 16/20 | 0/16 | 272/334 | 16/16 | 0/16 | 0/16 | 16/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps. Lowered stances use the 2 cm threshold. The count pools both feet across passing walks.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +18,000,000 | 6.15 | 19.80 | 100.00 | 100.00 | 1.25 | 2.93 | 41.85 |
| H | +20,000,000 | 5.90 | 18.82 | 96.61 | 97.36 | 1.30 | 2.99 | 42.52 |
| V4 | +20,000,000 | 5.83 | 18.70 | 92.07 | 92.51 | 1.30 | 2.94 | 43.31 |
| H | +22,000,000 | 5.69 | 18.12 | 100.00 | 100.00 | 1.37 | 2.98 | 44.80 |
| V4 | +22,000,000 | 5.80 | 18.56 | 66.06 | 66.69 | 1.30 | 3.00 | 44.74 |
| H | +24,000,000 | 5.74 | 18.36 | 100.00 | 100.00 | 1.34 | 3.06 | 42.46 |
| V4 | +24,000,000 | 5.46 | 17.50 | 61.55 | 67.45 | 1.29 | 3.07 | 42.88 |
| H | +26,000,000 | 5.54 | 17.82 | 100.00 | 100.00 | 1.33 | 3.09 | 41.42 |
| V4 | +26,000,000 | 5.30 | 16.78 | 16.53 | 20.39 | 1.38 | 3.00 | 45.07 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| H | +20,000,000 | 6 | 6/6 | 6/6 | 0/6 | — | 0/6 | Failed (fewer than 16 source walks, fewer than 16 branch walks, fewer than 10 matches, toe-support rate above the 10% limit) |
| V4 | +20,000,000 | 11 | 11/11 | 10/11 | 0/11 | 0/1 | 0/11 | Failed (fewer than 16 source walks, toe-support rate above the 10% limit) |
| H | +22,000,000 | 10 | 10/10 | 10/10 | 0/10 | — | 0/10 | Failed (fewer than 16 source walks, fewer than 16 branch walks, toe-support rate above the 10% limit) |
| V4 | +22,000,000 | 9 | 9/9 | 2/9 | 0/9 | 0/7 | 0/9 | Failed (fewer than 16 source walks, fewer than 16 branch walks, fewer than 10 matches, toe-support rate above the 10% limit) |
| H | +24,000,000 | 11 | 11/11 | 11/11 | 0/11 | — | 0/11 | Failed (fewer than 16 source walks, toe-support rate above the 10% limit) |
| V4 | +24,000,000 | 9 | 9/9 | 3/9 | 0/9 | 0/6 | 0/9 | Failed (fewer than 16 source walks, fewer than 16 branch walks, fewer than 10 matches, toe-support rate above the 10% limit) |
| H | +26,000,000 | 9 | 9/9 | 9/9 | 0/9 | — | 0/9 | Failed (fewer than 16 source walks, fewer than 16 branch walks, fewer than 10 matches, toe-support rate above the 10% limit) |
| V4 | +26,000,000 | 11 | 11/11 | 0/11 | 0/11 | 0/11 | 0/11 | Failed (fewer than 16 source walks) |

## Why walks were excluded

| Held-out fit | Added steps | Ended by 2 s | Ended later before timeout | Early ending range (s) | Completed but failed checks | Passed |
|---|---:|---:|---:|---:|---:|---:|
| Source | +18,000,000 | 1 | 0 | 1.240–1.240 | 0 | 19 |
| H | +26,000,000 | 9 | 0 | 1.288–1.544 | 0 | 11 |
| V4 | +26,000,000 | 4 | 0 | 1.184–1.472 | 0 | 16 |

The 2 s split describes the first steps. It has no effect on the walking decision. Early terminations do not count as corrected walks. The [walk check counts](Phase4E12-Checks.csv) include all 20 starts per row. A trial can miss more than one check.

## Training signals

The two arms started with the same policy and the same first rollout observations, actions, episode starts and value predictions. The full first rollout hashes differed when rewards, returns and advantages were included.

Each row covers a block of two million additional steps. Both arms tracked the same 2 cm threshold throughout. Early endings count training episodes that terminated before the time limit.

| Arm | Block end | Episodes | Early endings | Torso height (m) | Start term | Foot reward | Joint share | At 2 cm / loaded ticks | 2 cm (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| H | +20M | 2202 | 304 | 1.250 | 0.0000 | 2.313 | 0.000 | 240898/2041509 | 11.80 |
| V4 | +20M | 2307 | 464 | 1.246 | -0.0079 | 1.010 | 0.188 | 290430/2081656 | 13.95 |
| H | +22M | 2100 | 161 | 1.245 | 0.0000 | 2.636 | 0.000 | 236501/2033213 | 11.63 |
| V4 | +22M | 2159 | 225 | 1.245 | -0.0043 | 1.104 | 0.210 | 296739/2084582 | 14.23 |
| H | +24M | 2106 | 108 | 1.244 | 0.0000 | 2.730 | 0.000 | 238027/2041824 | 11.66 |
| V4 | +24M | 2119 | 145 | 1.242 | -0.0031 | 1.282 | 0.250 | 311541/2059079 | 15.13 |
| H | +26M | 2068 | 85 | 1.243 | 0.0000 | 2.747 | 0.000 | 243407/2046945 | 11.89 |
| V4 | +26M | 2095 | 119 | 1.239 | -0.0053 | 1.473 | 0.292 | 377717/2036102 | 18.55 |

Each tick measures one loaded foot at the last physics substep of a control step. A hit requires that foot to be loaded on both the current and previous ticks with heel clearance at or below the threshold on both. Both feet can count on the same step. Hits include overlapping pairs, falls and other training episodes. These counts cannot establish stance-level success or how many walks passed.

The start term rewards early foot separation and penalizes instability during the first two seconds. The joint share is the component of the foot reward that encourages level feet and moderate knee flexion. It is already included in the foot reward. All rewards in this table are mean points per transition, including zero values when the term is inactive. Heights and rewards weight every transition equally. The reward formulas differ across branches. Reward magnitudes alone cannot establish better walking. [Training table](Phase4E12-Training.csv)

## Reading the comparisons

- Both branches reload the same Phase 4E.11 V3 policy, Adam state and normalization statistics. Both reset the environments and random streams. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075. H controls for the extra training at the same learning rate.
- Development starts 481000–481019 are shared with Phase 4E.11. Fresh held-out starts 540000–540019 are common to the +18M source and both +26M policies. These trials test variation in initial conditions with one training seed. Generalization across training seeds remains untested.
- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.
- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.
- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.
- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires at least 16 walks per fit, at least 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.
- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.
- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.
- In the pairs file, left and left_steps identify the earlier model or the H comparator. The arm and added_steps columns identify the right model. Source columns refer to the left model and changes are right minus left. The H to V4 comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.

[Summary](Phase4E12-Summary.csv) · [Matched comparisons](Phase4E12-Pairs.csv) · [Three-way comparisons](Phase4E12-Triples.csv) · [Episodes](Phase4E12-Episodes.csv)
