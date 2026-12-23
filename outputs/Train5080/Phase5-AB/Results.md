# Phase 5 · Walker2d continuation at two tracking strengths

Queue status **done**. The run took 0:09:33. Verified fits accounted for 12,000,000 of 12,000,000 scheduled steps.

1/3 cases passed all adaptation checks. This report covers the pilot only.

| Case | Seed | Baseline | Pair integrity | A · 1.0× | B · 1.5× | Decision |
|---|---:|---|---|---|---|---|
| Rapid | 710002 | Pass | Pass | Fail | Fail | Fail |
| Toe | 840001 | Pass | Pass | Fail | Fail | Fail |
| Flight | 830002 | Pass | Pass | Fail | Pass | Pass |

Each arm requires 16 of 20 valid walks with both repair retention and command following. The prior baseline and Preserve results must hold. Either successful arm can qualify its case.

Both arms resume the same 2M Respond policy. They share initial actions and states. The tracking cost differs from the first step.

| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |
|---|---|---:|---:|---:|---:|---:|---:|
| Rapid-A | done | 19 | 19 | 0 | 0 | 0 | 0 |
| Toe-A | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Flight-A | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Rapid-B | done | 19 | 19 | 0 | 0 | 0 | 0 |
| Toe-B | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Flight-B | done | 20 | 20 | 19 | 19 | 0 | 0 |

These results apply to three selected cases with one training seed each. Eligibility for Phase 6 also requires independent review.

[Queue lock](lock.json) · [Full results](results.json) · [Design](Protocol.md)
