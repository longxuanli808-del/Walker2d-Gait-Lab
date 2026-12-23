# Phase 5 · Walker2d targeted speed checks

Queue status **done**. The run took 0:10:33. Verified fits accounted for 8,000,000 of 8,000,000 scheduled steps.

0/2 cases passed all adaptation checks. This report covers the pilot only.

| Case | Seed | Baseline | Pair integrity | Control | Variant | Decision |
|---|---:|---|---|---|---|---|
| Rapid | 710002 | Pass | Pass | Fail | Fail | Fail |
| Toe | 840001 | Pass | Pass | Fail | Fail | Fail |

Each arm requires 16 of 20 valid walks with both repair retention and command following. The prior baseline and Preserve results must hold. Either successful arm can qualify its case.

Each pair resumes the same 4M adaptation endpoint, Rapid-A or Toe-B.  The first rollout is identical. The intervention applies after the initial neutral block.

| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |
|---|---|---:|---:|---:|---:|---:|---:|
| Rapid-Control | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Toe-Control | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Rapid-Variant | done | 19 | 19 | 0 | 0 | 0 | 0 |
| Toe-Variant | done | 20 | 20 | 1 | 1 | 0 | 0 |

These results apply to two selected cases with one training seed each. Eligibility for Phase 6 also requires independent review.

[Queue lock](lock.json) · [Full results](results.json) · [Design](Protocol.md)
