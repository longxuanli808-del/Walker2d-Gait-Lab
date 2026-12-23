# Phase 5 · Walker2d extended speed checks

Queue status **done**. The run took 0:15:19. Verified fits accounted for 24,000,000 of 24,000,000 scheduled steps.

1/2 cases passed all adaptation checks. This report covers the pilot only.

| Case | Seed | Baseline | Pair integrity | Control | Variant | Decision |
|---|---:|---|---|---|---|---|
| Rapid | 710002 | Pass | Pass | Fail | Fail | Fail |
| Toe | 840001 | Pass | Pass | Fail | Pass | Pass |

Each arm requires 16 of 20 valid walks with both repair retention and command following. The prior baseline and Preserve results must hold. Either successful arm can qualify its case.

Rapid continues two matched branches. Toe repeats one training path with two evaluation gains. Only the final 6M extension endpoint determines eligibility.

| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |
|---|---|---:|---:|---:|---:|---:|---:|
| Rapid-Control | done | 19 | 19 | 0 | 0 | 0 | 0 |
| Toe-Control | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Rapid-Variant | done | 19 | 19 | 8 | 8 | 0 | 0 |
| Toe-Variant | done | 20 | 20 | 20 | 20 | 0 | 0 |

These results apply to two selected cases with one training seed each. Eligibility for Phase 6 also requires independent review.

[Queue lock](lock.json) · [Full results](results.json) · [Design](Protocol.md)
