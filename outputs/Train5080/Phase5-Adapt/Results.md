# Phase 5 · Walker2d adaptation from the repaired endpoints

Queue status **done**. The run took 0:09:22. Verified fits accounted for 12,000,000 of 12,000,000 scheduled steps.

0/3 cases passed all adaptation checks. This report covers the pilot only.

| Case | Seed | Baseline | Pair integrity | Preserve | Respond | Decision |
|---|---:|---|---|---|---|---|
| Rapid | 710002 | Pass | Pass | Pass | Fail | Fail |
| Toe | 840001 | Pass | Pass | Pass | Fail | Fail |
| Flight | 830002 | Pass | Pass | Pass | Fail | Fail |

Preserve requires at least 16 valid walks, complete measurements and a target fault in at most 10% of valid walks. Respond requires at least 16 starts with a valid walk, the repair maintained and speed tracking achieved together. Each fit has 20 test starts.

Each pair starts at the same repair, sees the same initial rollout and shares 20 test starts. The first speed change occurs after the first rollout.

| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |
|---|---|---:|---:|---:|---:|---:|---:|
| Rapid-Preserve | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Toe-Preserve | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Flight-Preserve | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Rapid-Respond | done | 19 | 19 | 0 | 0 | 0 | 0 |
| Toe-Respond | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Flight-Respond | done | 20 | 20 | 0 | 0 | 0 | 0 |

These results apply to three selected cases with one training seed each. Eligibility for Phase 6 also requires independent review.

[Queue lock](lock.json) · [Full results](results.json) · [Baseline](baseline/summary.json)
