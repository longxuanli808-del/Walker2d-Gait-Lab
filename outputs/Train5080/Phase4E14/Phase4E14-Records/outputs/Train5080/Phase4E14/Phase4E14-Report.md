# Walker2d | Excess flight at equal training budgets

Phase 4E.14 · Retrospective control · One training seed (37401)

## Primary comparison on 20 held-out starts

**The 10M comparison missed the numerical repair criteria.** Excess flight affected 2/8 R0 walks and 0/8 R1 walks at comparable speeds. R0 passed 8/20 walking trials. R1 passed 20/20, including 20/20 strict walks. R0 supplied too few walks to establish the target fault reliably. Unmet criteria include R0 walks <16, matches <10, R0 overall fault rate <30%, R0 paired fault rate <30%.

R0 continued its original reward to 10 million steps. R1 had already reached 10 million steps in Phase 4E.13. These 20 starts were held out from training, but their R1 results were known before the R0 extension. This comparison is exploratory.

## What changed as R0 trained longer?

On the same 20 starts, R0 gained 1 walking passes and lost 12 between 2M and 10M. Excess flight affected 19/19 valid walks at 2M and 2/8 at 10M. 7 starts passed the walking and speed checks at both R0 checkpoints.

The first four rows track R0 over time. The next four compare R0 with R1 after the same amount of training. Each row requires a measurable event on both sides of a matched pair.

| Comparison | Event | Pairs | First | Second | First only | Second only |
|---|---|---:|---:|---:|---:|---:|
| R0 2M → R0 10M | excess flight | 7 | 7/7 | 1/7 | 6 | 0 |
| R0 2M → R0 10M | persistent toe posture | 7 | 7/7 | 7/7 | 0 | 0 |
| R0 2M → R0 10M | rapid short steps | 7 | 0/7 | 0/7 | 0 | 0 |
| R0 2M → R0 10M | hard landings | 7 | 0/7 | 0/7 | 0 | 0 |
| R0 10M → R1 10M | excess flight | 8 | 2/8 | 0/8 | 2 | 0 |
| R0 10M → R1 10M | persistent toe posture | 8 | 8/8 | 0/8 | 8 | 0 |
| R0 10M → R1 10M | rapid short steps | 8 | 0/8 | 0/8 | 0 | 0 |
| R0 10M → R1 10M | hard landings | 8 | 0/8 | 0/8 | 0 | 0 |

## Walking and flight across checkpoints

Each policy faces the same 20 starts within a split. A walk must finish 8 s, meet eligibility requirements and pass all eleven gait checks. The flight screen allows up to 20% unsupported time. A strict walk allows up to 10%. Excess flight means more than 10% of the final seven seconds without support. Support requires either foot to sustain a load of at least 5% of body weight for 8 ms. Speed and unsupported time are means across passing walks. A dash means the outcome could not be scored.

| Starts | Steps | Arm | Full 8 s | Walks | Strict | Events / walks | Unsupported | Speed (m/s) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Held-out | 2M | R0 | 19/20 | 19/20 | 0/20 | 19/19 | 11.84% | 1.303 |
| Held-out | 2M | R1 | 0/20 | 0/20 | 0/20 | — | — | — |
| Held-out | 10M | R0 | 8/20 | 8/20 | 6/20 | 2/8 | 9.34% | 1.311 |
| Held-out | 10M | R1 | 20/20 | 20/20 | 20/20 | 0/20 | 0.09% | 1.321 |
| Development | 2M | R0 | 19/20 | 19/20 | 0/20 | 19/19 | 11.68% | 1.300 |
| Development | 2M | R1 | 0/20 | 0/20 | 0/20 | — | — | — |
| Development | 4M | R0 | 20/20 | 20/20 | 0/20 | 20/20 | 10.77% | 1.299 |
| Development | 4M | R1 | 0/20 | 0/20 | 0/20 | — | — | — |
| Development | 6M | R0 | 20/20 | 20/20 | 7/20 | 13/20 | 10.35% | 1.330 |
| Development | 6M | R1 | 20/20 | 0/20 | 0/20 | — | — | — |
| Development | 8M | R0 | 20/20 | 16/20 | 16/20 | 0/16 | 8.94% | 1.322 |
| Development | 8M | R1 | 20/20 | 20/20 | 20/20 | 0/20 | 0.16% | 1.338 |
| Development | 10M | R0 | 11/20 | 9/20 | 5/20 | 4/9 | 10.10% | 1.317 |
| Development | 10M | R1 | 20/20 | 20/20 | 20/20 | 0/20 | 0.10% | 1.321 |

## Matched starts at equal budgets

A matched pair requires two valid walks with identical starting states and a speed difference of at most 0.20 m/s. Both policies need at least 16/20 walks. R1 also needs 16/20 strict walks. R0 must show excess flight in at least 30% of its valid walks. At least 10 pairs must qualify, with excess flight in at least 30% of matched R0 walks and at most 10% of matched R1 walks. The change in unsupported time is the paired mean for R1 minus R0 in percentage points.

| Starts | Steps | Pairs | R0 events | R1 events | Change (pp) | Screen | Unmet criteria |
|---|---:|---:|---:|---:|---:|---|---|
| Held-out | 2M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Held-out | 10M | 8 | 2/8 | 0/8 | -9.26 | Missed | R0 walks <16, matches <10, R0 overall fault rate <30%, R0 paired fault rate <30% |
| Development | 2M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Development | 4M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Development | 6M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Development | 8M | 16 | 0/16 | 0/16 | -8.78 | Missed | R0 overall fault rate <30%, R0 paired fault rate <30% |
| Development | 10M | 9 | 4/9 | 0/9 | -9.98 | Missed | R0 walks <16, matches <10 |

## Secondary gait observations

These checks do not change the flight decision. Persistent toe posture means that, for at least one foot, 80% or more of its eligible stances never lowered the heel to within 2 cm of the floor for two consecutive loaded samples. Each foot needs at least three complete measurable stances. The adjacent columns vary the cutoff to 1 and 3 cm. Lowering describes foot geometry under load. The sensor measures force on the whole foot.

Rapid short steps require more than five steps per second and median placement below 30 cm. Hard landings require the touchdown load statistic to exceed four times body weight. Event denominators count measurable walking trials. The lowered column pools individual stances of both feet within those trials.

| Starts | Arm | Toe (2 cm) | Toe (1 cm) | Toe (3 cm) | Lowered / stances | Rapid steps | Hard landings |
|---|---|---:|---:|---:|---:|---:|---:|
| Held-out | R0 2M | 19/19 | 19/19 | 19/19 | 0/423 | 0/19 | 0/19 |
| Held-out | R1 2M | — | — | — | — | — | — |
| Held-out | R0 10M | 8/8 | 8/8 | 8/8 | 4/174 | 0/8 | 0/8 |
| Held-out | R1 10M | 0/20 | 0/20 | 0/20 | 352/352 | 0/20 | 0/20 |
| Development | R0 2M | 19/19 | 19/19 | 19/19 | 0/421 | 0/19 | 0/19 |
| Development | R1 2M | — | — | — | — | — | — |
| Development | R0 4M | 20/20 | 20/20 | 20/20 | 0/419 | 0/20 | 0/20 |
| Development | R1 4M | — | — | — | — | — | — |
| Development | R0 6M | 20/20 | 20/20 | 20/20 | 0/440 | 0/20 | 0/20 |
| Development | R1 6M | — | — | — | — | — | — |
| Development | R0 8M | 16/16 | 16/16 | 16/16 | 1/336 | 0/16 | 0/16 |
| Development | R1 8M | 0/20 | 0/20 | 0/20 | 380/380 | 0/20 | 0/20 |
| Development | R0 10M | 9/9 | 9/9 | 9/9 | 11/203 | 0/9 | 0/9 |
| Development | R1 10M | 0/20 | 0/20 | 0/20 | 351/351 | 0/20 | 0/20 |

## Why walks failed

All 20 starts remain in the walking denominator. An early termination or failed gait check leaves the flight and secondary events unscored. A completed trial can fail several checks.

| Starts | Arm | Early exits | Median early duration (s) | Failed after 8 s | Failed checks on completed trials |
|---|---|---:|---:|---:|---|
| Held-out | R0 2M | 1 | 1.448 | 0 | None |
| Held-out | R1 2M | 20 | 1.688 | 0 | — |
| Held-out | R0 10M | 12 | 1.720 | 0 | None |
| Held-out | R1 10M | 0 | — | 0 | None |
| Development | R0 2M | 1 | 1.488 | 0 | None |
| Development | R1 2M | 20 | 1.680 | 0 | — |
| Development | R0 4M | 0 | — | 0 | None |
| Development | R1 4M | 20 | 2.128 | 0 | — |
| Development | R0 6M | 0 | — | 0 | None |
| Development | R1 6M | 0 | — | 20 | step timing (1), symmetry (20) |
| Development | R0 8M | 0 | — | 4 | foot drag (4) |
| Development | R1 8M | 0 | — | 0 | None |
| Development | R0 10M | 9 | 1.648 | 2 | foot drag (1), step timing (1), symmetry (1) |
| Development | R1 10M | 0 | — | 0 | None |

## Design and limitations

R0 was selected retrospectively from Phase 4E.03 (cadence1-37401), archived as flight0 in Phase 4E.06 and continued with the original reward. Both rewards already penalize time off the ground. R1 adds a cost of 0.50 per control step when neither foot bears 5% of body weight on the first physics substep. Neither reward explicitly targets heel lowering.

Both policies began with the same seed and starting weights. Each continuation restored its own 2M model, optimizer and normalization statistics. Episodes and random streams restarted. The 10M comparison controls for training budget within this seed. Repetition across independent training seeds remains untested.

The 280 recorded trajectories cover 40 distinct starts. The development split uses 462000–462019. The held-out split uses 550000–550019. Intermediate checkpoints describe training progress. The primary comparison uses 10M only.

[Replay](Replay.html) · [Figure](Phase4E14-Figure.pdf) · [Summary](Phase4E14-Summary.csv) · [Matched comparisons](Phase4E14-Pairs.csv) · [Trial data](Phase4E14-Trials.csv) · [Training log](Phase4E14-Training.csv) · [Protocol](Protocol.json)
