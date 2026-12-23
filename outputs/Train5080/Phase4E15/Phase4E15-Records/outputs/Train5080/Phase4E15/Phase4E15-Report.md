# Walker2d | R0 after a lower learning rate

Phase 4E.15 · Plan A · Exploratory follow-up · One training seed (37401)

## Primary result at 10 million steps

**R0 did not qualify on the original 20 evaluation starts.** Plan A produced 20/20 walks, including 20/20 strict walks. Excess flight affected 0/20 valid walks (0.0%). Walking met the minimum, but excess flight affected fewer than 30% of valid walks. The target fault was too infrequent to qualify this R0 checkpoint.

On the same 20 starts, the historical policy passed 8/20. Plan A gained 12 and lost 0 walking passes. The fresh starts produced 20/20 walks. Excess flight affected 0/20 of these walks. This secondary check does not change the primary decision.

The R0 screen requires at least 16/20 walks and excess flight in at least 30% of valid walks. The screen asks whether a walking baseline still exhibits the target fault. A repair comparison requires a separate R1 policy.

![Walking and excess flight at each checkpoint](Phase4E15-Figure.png)

## Walking and flight

The two rows at six million steps represent the same checkpoint. Subsequent checkpoints align with complete PPO updates at roughly 500,000-step intervals. The table gives exact step counts. Only Plan A on the original held-out starts at 10 million steps determines the primary result.

| Starts | Steps | R0 | Full 8 s | Walks | Strict | Excess / walks | Mean unsupported | Speed (m/s) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Held-out | 10,000,000 | Historical | 8/20 | 8/20 | 6/20 | 2/8 | 9.34% | 1.311 |
| Held-out | 10,000,000 | Plan A | 20/20 | 20/20 | 20/20 | 0/20 | 9.20% | 1.322 |
| Fresh | 10,000,000 | Plan A | 20/20 | 20/20 | 20/20 | 0/20 | 9.33% | 1.323 |
| Development | 6,000,000 | Historical | 20/20 | 20/20 | 7/20 | 13/20 | 10.35% | 1.330 |
| Development | 6,000,000 | Plan A | 20/20 | 20/20 | 7/20 | 13/20 | 10.35% | 1.330 |
| Development | 6,499,200 | Plan A | 20/20 | 20/20 | 15/20 | 5/20 | 9.73% | 1.340 |
| Development | 6,998,400 | Plan A | 20/20 | 20/20 | 20/20 | 0/20 | 9.41% | 1.340 |
| Development | 7,497,600 | Plan A | 20/20 | 20/20 | 19/20 | 1/20 | 9.38% | 1.335 |
| Development | 8,000,000 | Historical | 20/20 | 16/20 | 16/20 | 0/16 | 8.94% | 1.322 |
| Development | 8,000,000 | Plan A | 20/20 | 18/20 | 18/20 | 0/18 | 9.34% | 1.335 |
| Development | 8,499,200 | Plan A | 20/20 | 19/20 | 19/20 | 0/19 | 9.30% | 1.331 |
| Development | 8,998,400 | Plan A | 20/20 | 18/20 | 18/20 | 0/18 | 9.19% | 1.332 |
| Development | 9,497,600 | Plan A | 20/20 | 20/20 | 17/20 | 3/20 | 9.73% | 1.323 |
| Development | 10,000,000 | Historical | 11/20 | 9/20 | 5/20 | 4/9 | 10.10% | 1.317 |
| Development | 10,000,000 | Plan A | 20/20 | 20/20 | 20/20 | 0/20 | 9.26% | 1.322 |

A walk must complete eight seconds, satisfy eligibility and pass all eleven gait checks. The flight screen permits at most 20% unsupported time. More than 10% unsupported time over the final seven seconds counts as excess flight. A strict walk stays at or below 10%. Support requires a load of at least 5% of body weight on one foot for at least 8 ms. Event counts, speed and average unsupported time use valid walks only. A dash indicates an unavailable measure.

## Same starts, comparable speeds

The paired results below are descriptive. Gains and losses use all 20 common starts. The event comparison requires a walk under both schedules and speeds within 0.20 m/s. The last column gives the paired mean change in unsupported time in percentage points, calculated as Plan A minus historical.

| Starts | Steps | Gained | Lost | Both walk | Matched | Historical events | Plan A events | Change (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Held-out | 10,000,000 | 12 | 0 | 8 | 8 | 2/8 | 0/8 | -0.18 |
| Development | 6,000,000 | 0 | 0 | 20 | 20 | 13/20 | 13/20 | +0.00 |
| Development | 8,000,000 | 4 | 2 | 14 | 14 | 0/14 | 0/14 | +0.36 |
| Development | 10,000,000 | 11 | 0 | 9 | 9 | 4/9 | 0/9 | -0.89 |

## Starting motion and secondary gait observations

For every trial lasting at least one second, we measured the largest horizontal separation between foot centers from 0 to 1 s inclusive and report the median in centimeters. An early lead requires either foot to lead by at least 10 cm for five consecutive pose samples at 125 Hz during this interval. Starting motion includes later failed walks.

The toe measure requires at least three complete measurable stances per foot. Persistent toe posture means that for at least one foot, the heel failed to lower to within 2 cm of the floor for two consecutive loaded samples in at least 80% of its stances. This measures geometry under load. Rapid short steps require more than five steps per second and median placement below 30 cm. A hard landing requires the touchdown load statistic to exceed four times body weight. These observations do not change the screen.

| Starts | R0 | Steps | First second (cm) | Early lead | Persistent toe | Heel lowered / stances | Rapid steps | Hard landings |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Held-out | Historical | 10,000,000 | 2.88 | 2/20 | 8/8 | 4/174 | 0/8 | 0/8 |
| Held-out | Plan A | 10,000,000 | 42.39 | 17/20 | 20/20 | 0/439 | 0/20 | 0/20 |
| Fresh | Plan A | 10,000,000 | 43.37 | 19/20 | 20/20 | 0/441 | 0/20 | 0/20 |
| Development | Historical | 6,000,000 | 47.83 | 19/20 | 20/20 | 0/440 | 0/20 | 0/20 |
| Development | Plan A | 6,000,000 | 47.83 | 19/20 | 20/20 | 0/440 | 0/20 | 0/20 |
| Development | Plan A | 6,499,200 | 47.25 | 20/20 | 20/20 | 0/439 | 0/20 | 0/20 |
| Development | Plan A | 6,998,400 | 44.25 | 18/20 | 20/20 | 0/436 | 0/20 | 0/20 |
| Development | Plan A | 7,497,600 | 43.87 | 18/20 | 20/20 | 0/436 | 0/20 | 0/20 |
| Development | Historical | 8,000,000 | 3.36 | 4/20 | 16/16 | 1/336 | 0/16 | 0/16 |
| Development | Plan A | 8,000,000 | 38.19 | 14/20 | 18/18 | 0/392 | 0/18 | 0/18 |
| Development | Plan A | 8,499,200 | 36.39 | 14/20 | 19/19 | 0/414 | 0/19 | 0/19 |
| Development | Plan A | 8,998,400 | 38.22 | 16/20 | 18/18 | 0/395 | 0/18 | 0/18 |
| Development | Plan A | 9,497,600 | 42.90 | 19/20 | 20/20 | 0/441 | 0/20 | 0/20 |
| Development | Historical | 10,000,000 | 1.84 | 1/20 | 9/9 | 11/203 | 0/9 | 0/9 |
| Development | Plan A | 10,000,000 | 42.63 | 19/20 | 20/20 | 0/441 | 0/20 | 0/20 |

## Why walks failed

All 20 trials count toward the walking rate. A completed trial may fail several checks. Failed walks receive no flight, toe, step or impact label.

| Starts | R0 | Steps | Early exits | Median early duration (s) | Failed after 8 s | Failed checks on completed trials |
|---|---|---:|---:|---:|---:|---|
| Held-out | Historical | 10,000,000 | 12 | 1.720 | 0 | None |
| Held-out | Plan A | 10,000,000 | 0 | — | 0 | None |
| Fresh | Plan A | 10,000,000 | 0 | — | 0 | None |
| Development | Historical | 6,000,000 | 0 | — | 0 | None |
| Development | Plan A | 6,000,000 | 0 | — | 0 | None |
| Development | Plan A | 6,499,200 | 0 | — | 0 | None |
| Development | Plan A | 6,998,400 | 0 | — | 0 | None |
| Development | Plan A | 7,497,600 | 0 | — | 0 | None |
| Development | Historical | 8,000,000 | 0 | — | 4 | foot drag (4) |
| Development | Plan A | 8,000,000 | 0 | — | 2 | foot drag (2) |
| Development | Plan A | 8,499,200 | 0 | — | 1 | foot drag (1) |
| Development | Plan A | 8,998,400 | 0 | — | 2 | foot drag (2) |
| Development | Plan A | 9,497,600 | 0 | — | 0 | None |
| Development | Historical | 10,000,000 | 9 | 1.648 | 2 | foot drag (1), step timing (1), symmetry (1) |
| Development | Plan A | 10,000,000 | 0 | — | 0 | None |

## Design and limitations

Both runs used the original R0 reward. The historical run used a learning rate of 0.0003 and continued through the 6M checkpoint. Plan A restored that checkpoint with its optimizer and normalization statistics, restarted episodes and random streams, and used 0.0001 for the final 4M steps. Differences may reflect both the restart and the learning rate. This comparison cannot isolate their effects.

The historical outcomes were known before Plan A. The development starts are 462000–462019, the original held-out starts are 550000–550019 and the fresh starts are 560000–560019. The 300 evaluation rows include repeated observations of 60 starting states. Replication with independent training seeds is still pending.

[Summary](Phase4E15-Summary.csv) · [Matched starts](Phase4E15-Pairs.csv) · [Trial data](Phase4E15-Trials.csv)
