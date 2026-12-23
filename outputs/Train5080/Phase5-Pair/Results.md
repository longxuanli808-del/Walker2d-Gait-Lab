# Phase 5 · Walker2d targeted speed checks

Queue status **done**. The run took 0:04:16. Verified fits accounted for 2,000,000 of 2,000,000 scheduled steps.

0/2 cases passed all adaptation checks. This report covers the pilot only.

| Case | Seed | Baseline | Pair integrity | Control | Variant | Decision |
|---|---:|---|---|---|---|---|
| Rapid | 710002 | Pass | Pass | Fail | Fail | Fail |
| Toe | 840001 | Pass | Pass | Fail | Fail | Fail |

Each arm requires 16 of 20 valid walks with both repair retention and command following. The prior baseline and Preserve results must hold. Either successful arm can qualify its case.

Rapid compares equal training budgets. Toe uses the same frozen policy twice, changing only the command input at evaluation.

| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |
|---|---|---:|---:|---:|---:|---:|---:|
| Rapid-Variant | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Toe-Control | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Toe-Variant | done | 20 | 20 | 14 | 14 | 0 | 0 |
| Rapid-Control | done | 20 | 20 | 0 | 0 | 0 | 0 |

These results apply to two selected cases with one training seed each. Eligibility for Phase 6 also requires independent review.

[Queue lock](lock.json) · [Full results](results.json) · [Design](Protocol.md)
