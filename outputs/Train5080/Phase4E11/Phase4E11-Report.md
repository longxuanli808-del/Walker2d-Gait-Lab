# Walker2d | Heel lowering and the return of rapid short steps

Phase 4E.11 · done · 12/12 evaluation sets available · training seed 47401

The shared source is the H model at +10 million steps from Phase 4E.10. Both branches trained for eight million additional steps. Step counts in this report are cumulative since the C policy at 8 million steps in Phase 4E.7.

H continues with the existing heel reward. V3 replaces that term with a staged reward. Both branches retain the earlier gait criteria and rapid-step checks. The comparison tests the complete intervention. It cannot isolate the effects of individual reward components.

**Arm labels.** The archived protocol retains the earlier comparison names U and H in its criteria paragraph. Its intervention and the training configuration assign heel0 to H and heel1 to V3 for this study. This report follows the deployed assignments.

## Primary endpoint on held-out starts

**V3 heel repair at +18M** · Failed (fewer than 16 branch walks, toe-support rate above the 10% limit). V3 passed walking checks on 14/20 starts. The source passed on 20/20.

On 14 speed-matched walks, persistent toe support changed from 14/14 to 14/14. It resolved on 0 starts and appeared on 0 previously unaffected starts. Mean heel clearance changed by -6.24 cm.

Rapid short steps returned in 0/14 matched walks initially free of rapid short steps.

No matched walk met both conditions of toe correction and absence of rapid short steps at the source. Recurrence after correction cannot be assessed.

**H control at +18M** · Failed (toe-support rate above the 10% limit). H passed walking checks on 18/20 starts.

Of 14 walks matched directly between H and V3 at +18M, 14 in H and 14 in V3 showed persistent toe support. Rapid short steps occurred in 0 in H and 0 in V3. Mean heel clearance was -2.95 cm in V3 relative to H.

## Same starts across all three policies

14/20 held-out starts passed all three walking screens with a speed range of at most 0.20 m/s. Each row below uses this one shared subset.

| Policy | Persistent toe support | Heel (cm) | Rapid steps | Rapid returns | Returns after toe correction | New hard landings |
|---|---:|---:|---:|---:|---:|---:|
| Source | 14/14 | 12.40 | 0/14 | — | — | — |
| H | 14/14 | 9.12 | 0/14 | 0/14 | — | 0/14 |
| V3 | 14/14 | 6.17 | 0/14 | 0/14 | — | 0/14 |

## Held-out results by budget

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Lowered / stances | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +10,000,000 | 20/20 | 20/20 | 20/20 | 0/454 | 20/20 | 20/20 | 0/20 | 0/20 |
| H | +18,000,000 | 18/20 | 18/20 | 18/18 | 0/362 | 18/18 | 18/18 | 0/18 | 0/20 |
| V3 | +18,000,000 | 14/20 | 14/20 | 14/14 | 0/275 | 14/14 | 8/14 | 0/14 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps. Lowered stances use the 2 cm threshold. The count pools both feet across passing walks.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +10,000,000 | 12.40 | 41.02 | 100.00 | 100.00 | 1.29 | 3.27 | 37.55 |
| H | +18,000,000 | 9.13 | 30.65 | 100.00 | 100.00 | 1.29 | 3.01 | 42.25 |
| V3 | +18,000,000 | 6.17 | 19.88 | 100.00 | 100.00 | 1.25 | 2.92 | 41.78 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| H | +18,000,000 | 18 | 18/18 | 18/18 | 0/18 | — | 0/18 | Failed (toe-support rate above the 10% limit) |
| V3 | +18,000,000 | 14 | 14/14 | 14/14 | 0/14 | — | 0/14 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |

## Development checkpoints

These checkpoints describe the training trajectory. The primary comparison uses the source and V3 at +18 million steps on held-out starts.

| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Lowered / stances | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +10,000,000 | 20/20 | 20/20 | 20/20 | 0/453 | 20/20 | 20/20 | 0/20 | 0/20 |
| H | +12,000,000 | 14/20 | 13/20 | 13/13 | 0/274 | 13/13 | 13/13 | 0/13 | 0/20 |
| V3 | +12,000,000 | 18/20 | 18/20 | 18/18 | 0/379 | 18/18 | 18/18 | 0/18 | 0/20 |
| H | +14,000,000 | 16/20 | 16/20 | 16/16 | 0/343 | 16/16 | 16/16 | 0/16 | 0/20 |
| V3 | +14,000,000 | 17/20 | 17/20 | 17/17 | 0/349 | 17/17 | 17/17 | 0/17 | 0/20 |
| H | +16,000,000 | 20/20 | 20/20 | 20/20 | 0/401 | 20/20 | 20/20 | 0/20 | 0/20 |
| V3 | +16,000,000 | 16/20 | 16/20 | 16/16 | 0/324 | 16/16 | 16/16 | 0/16 | 0/20 |
| H | +18,000,000 | 19/20 | 19/20 | 19/19 | 0/382 | 19/19 | 19/19 | 0/19 | 0/20 |
| V3 | +18,000,000 | 13/20 | 13/20 | 13/13 | 0/256 | 13/13 | 8/13 | 0/13 | 0/20 |

Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps. Lowered stances use the 2 cm threshold. The count pools both feet across passing walks.

| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | +10,000,000 | 12.40 | 41.00 | 100.00 | 100.00 | 1.29 | 3.27 | 37.50 |
| H | +12,000,000 | 11.64 | 37.95 | 100.00 | 100.00 | 1.29 | 3.17 | 39.09 |
| V3 | +12,000,000 | 10.64 | 34.14 | 100.00 | 100.00 | 1.22 | 3.13 | 36.67 |
| H | +14,000,000 | 10.86 | 36.18 | 100.00 | 100.00 | 1.30 | 3.12 | 41.56 |
| V3 | +14,000,000 | 9.14 | 29.10 | 100.00 | 100.00 | 1.21 | 3.04 | 38.42 |
| H | +16,000,000 | 9.73 | 32.57 | 100.00 | 100.00 | 1.27 | 3.05 | 41.15 |
| V3 | +16,000,000 | 7.66 | 24.43 | 100.00 | 100.00 | 1.23 | 3.02 | 39.35 |
| H | +18,000,000 | 9.09 | 30.56 | 100.00 | 100.00 | 1.29 | 3.02 | 42.16 |
| V3 | +18,000,000 | 6.15 | 19.80 | 100.00 | 100.00 | 1.25 | 2.93 | 41.85 |

| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| H | +12,000,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |
| V3 | +12,000,000 | 18 | 18/18 | 18/18 | 0/18 | — | 0/18 | Failed (toe-support rate above the 10% limit) |
| H | +14,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| V3 | +14,000,000 | 17 | 17/17 | 17/17 | 0/17 | — | 0/17 | Failed (toe-support rate above the 10% limit) |
| H | +16,000,000 | 20 | 20/20 | 20/20 | 0/20 | — | 0/20 | Failed (toe-support rate above the 10% limit) |
| V3 | +16,000,000 | 16 | 16/16 | 16/16 | 0/16 | — | 0/16 | Failed (toe-support rate above the 10% limit) |
| H | +18,000,000 | 19 | 19/19 | 19/19 | 0/19 | — | 0/19 | Failed (toe-support rate above the 10% limit) |
| V3 | +18,000,000 | 13 | 13/13 | 13/13 | 0/13 | — | 0/13 | Failed (fewer than 16 branch walks, toe-support rate above the 10% limit) |

## Why walks were excluded

| Held-out fit | Added steps | Ended before a full trial | Completed but failed walking checks | Passed |
|---|---:|---:|---:|---:|
| Source | +10,000,000 | 0 | 0 | 20 |
| H | +18,000,000 | 2 | 0 | 18 |
| V3 | +18,000,000 | 6 | 0 | 14 |

Early terminations do not count as corrected walks. The [walk check counts](Phase4E11-Checks.csv) include all 20 starts per row. A trial can miss more than one check.

## Training signals

The two arms started with the same policy and the same first rollout observations, actions, episode starts and value predictions. The full first rollout hashes differed when rewards, returns and advantages were included.

V3 reduced the heel target and torso ceiling every 2 million steps. H kept its previous heel reward. For comparison, both branches recorded how often they met each V3 heel target. The evaluation threshold remained 2 cm throughout.

| Arm | Block end | Heel target (cm) | V3 ceiling (m) | Mean torso height (m) | Heel reward | At target / loaded ticks | At 2 cm / loaded ticks | 2 cm (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H | +12M | 11 | — | 1.301 | 1.213 | 507290/2021208 | 197773/2021208 | 9.78 |
| V3 | +12M | 11 | 1.275 | 1.295 | 2.340 | 821841/2074972 | 223064/2074972 | 10.75 |
| H | +14M | 8 | — | 1.294 | 1.390 | 234387/2029031 | 209438/2029031 | 10.32 |
| V3 | +14M | 8 | 1.245 | 1.283 | 1.701 | 354773/2063630 | 212362/2063630 | 10.29 |
| H | +16M | 5 | — | 1.285 | 1.605 | 227211/2029729 | 214089/2029729 | 10.55 |
| V3 | +16M | 5 | 1.215 | 1.272 | 1.319 | 220100/2043448 | 202425/2043448 | 9.91 |
| H | +18M | 2 | — | 1.279 | 1.792 | 218098/2023109 | 218098/2023109 | 10.78 |
| V3 | +18M | 2 | 1.185 | 1.257 | 1.178 | 227202/2056225 | 227202/2056225 | 11.05 |

Each tick measures one loaded foot at the last physics substep of a control step. A hit requires that foot to be loaded on both the current and previous ticks with heel clearance at or below the threshold on both. Both feet can count on the same step. Hits include overlapping pairs, falls and other training episodes. These counts cannot establish stance-level success or how many walks passed.

Mean heights and heel rewards weight all transitions equally, including the shorter final rollout of each block. The reward formulas differ across branches. Reward magnitudes alone cannot establish better walking. [Training table](Phase4E11-Training.csv)

## Reading the comparisons

- Both branches reload the same Phase 4E.10 H policy, Adam state and normalization statistics. Both reset the environments and random streams. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075. H controls for the extra training at the same learning rate.
- Development starts 481000–481019 are shared with Phase 4E.10. Fresh held-out starts 530000–530019 are common to the +10M source and both +18M policies. These trials test variation in initial conditions with one training seed. Generalization across training seeds remains untested.
- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.
- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.
- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.
- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires at least 16 walks per fit, at least 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.
- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.
- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.
- In the pairs file, left and left_steps identify the earlier model or the H comparator. The arm and added_steps columns identify the right model. Source columns refer to the left model and changes are right minus left. The H to V3 comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.

[Summary](Phase4E11-Summary.csv) · [Matched comparisons](Phase4E11-Pairs.csv) · [Three-way comparisons](Phase4E11-Triples.csv) · [Episodes](Phase4E11-Episodes.csv)
