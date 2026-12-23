# Walker2d | Excess flight after extended training

Phase 4E.13 · Exploratory continuation · Training seed 37401

**R1 met the numerical screen at 10M.** It passed 20/20 walking trials and 20/20 strict trials on the held-out starts. Among 19 speed-matched pairs, 19 R0 walks and 0 R1 walks showed excess flight.

On the same 20 held-out starts, R1 passed 0/20 walks at 2M. At 10M it gained 20 passes and lost 0. These counts include every start.

## Walking and flight

Each row covers 20 starts. Walking requires a full 8 s, eligibility and all eleven checks. The flight screen allows up to 20% unsupported time. Strict walks allow up to 10%. An event means more than 10% unsupported time during the final 7 s. The scoring code samples each foot at 500 Hz and counts support when either foot bears at least 5% of body weight for at least 8 ms. Speed and unsupported time are means over passing walks only. A dash means unassessable.

| Starts | Policy | Full | Walks | Strict | Events / walks | Unsupported | Speed (m/s) | Median duration (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Held-out | R0 2M | 19/20 | 19/20 | 0/20 | 19/19 | 11.84% | 1.303 | 8.000 |
| Held-out | R1 2M | 0/20 | 0/20 | 0/20 | — | — | — | 1.688 |
| Held-out | R1 10M | 20/20 | 20/20 | 20/20 | 0/20 | 0.09% | 1.321 | 8.000 |
| Development | R0 2M | 19/20 | 19/20 | 0/20 | 19/19 | 11.68% | 1.300 | 8.000 |
| Development | R1 2M | 0/20 | 0/20 | 0/20 | — | — | — | 1.680 |
| Development | R1 4M | 0/20 | 0/20 | 0/20 | — | — | — | 2.128 |
| Development | R1 6M | 20/20 | 0/20 | 0/20 | — | — | — | 8.000 |
| Development | R1 8M | 20/20 | 20/20 | 20/20 | 0/20 | 0.16% | 1.338 | 8.000 |
| Development | R1 10M | 20/20 | 20/20 | 20/20 | 0/20 | 0.10% | 1.321 | 8.000 |

## Matched comparisons with frozen R0 at 2M

Both policies must walk from the same start with speeds within 0.20 m/s. R0 must show the fault on at least 30% of its valid walks. Each policy needs at least 16 walks and R1 needs at least 16 strict walks. At least 10 matched pairs must show aggregate event rates of ≥30% for R0 and ≤10% for R1. The change in unsupported time is R1 minus R0 in percentage points.

| Starts | R1 | Pairs | R0 events | R1 events | Change (pp) | Comparison | Unmet criteria |
|---|---|---:|---:|---:|---:|---|---|
| Held-out | 2M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Held-out | 10M | 19 | 19/19 | 0/19 | -11.74 | Met | None |
| Development | 2M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Development | 4M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Development | 6M | 0 | — | — | — | Unassessable | R1 walks <16, R1 strict walks <16, matches <10 |
| Development | 8M | 19 | 19/19 | 0/19 | -11.52 | Met | None |
| Development | 10M | 19 | 19/19 | 0/19 | -11.57 | Met | None |

## Why walks failed

Each early termination and each completed trial that failed a walking check is unscored for excess flight. A completed trial can fail multiple checks.

| Starts | Policy | Early | Median early duration (s) | Completed but failed | Failed checks on completed trials |
|---|---|---:|---:|---:|---|
| Held-out | R0 2M | 1 | 1.448 | 0 | None |
| Held-out | R1 2M | 20 | 1.688 | 0 | — |
| Held-out | R1 10M | 0 | — | 0 | None |
| Development | R0 2M | 1 | 1.488 | 0 | None |
| Development | R1 2M | 20 | 1.680 | 0 | — |
| Development | R1 4M | 20 | 2.128 | 0 | — |
| Development | R1 6M | 0 | — | 20 | step timing (1), symmetry (20) |
| Development | R1 8M | 0 | — | 0 | None |
| Development | R1 10M | 0 | — | 0 | None |

## Foot placement on completed trials

For each foot, measure the median forward separation at touchdown. Separate the shorter and longer sides within each trial, then average each across trials. A different foot can lead in each trial. The symmetry check requires both medians to reach 15 cm and the gap to be at most 25% of their average, along with sufficient forward placements. These diagnostic rows include completed trials that failed the walking checks.

| Starts | Policy | Measurable trials | Shorter side (cm) | Longer side (cm) | Shorter side below 15 cm |
|---|---|---:|---:|---:|---:|
| Held-out | R0 2M | 19 | 31.7 | 32.0 | 0 |
| Held-out | R1 10M | 20 | 36.0 | 36.2 | 0 |
| Development | R0 2M | 19 | 31.8 | 32.0 | 0 |
| Development | R1 6M | 20 | 2.9 | 19.5 | 20 |
| Development | R1 8M | 20 | 32.9 | 33.4 | 0 |
| Development | R1 10M | 20 | 36.0 | 36.2 | 0 |

## Scope

The original starts 462000–462019 track development. The held-out starts 550000–550019 compare the original policies with the prespecified 10M endpoint. These 180 trajectories cover 40 distinct starts and one training seed.

R1 resumed from its Phase 4E.6 checkpoint at 2M with the same reward, policy, optimizer state and normalization statistics. Its reward charges 0.50 per control step if neither foot bears 5% of body weight on the first physics substep. Episodes and random streams restarted. R0 remains the retrospectively selected 2M reference. The unequal budgets prevent isolating the reward effect. Independent training seeds would be needed to assess repeatability.

[Evaluation summary](Phase4E13-Summary.csv) · [Matched comparisons](Phase4E13-Pairs.csv) · [Secondary gait measures](Secondary-Gait-Measures.md) · [Replay](Replay.html)
