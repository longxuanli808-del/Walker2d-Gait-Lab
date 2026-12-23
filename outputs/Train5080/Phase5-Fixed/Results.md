# Phase 5 · Fixed-seed Walker2d checks

Queue status **done**. The run took 0:35:02. Verified fits accounted for 40,000,000 of 40,000,000 scheduled steps.

0/3 cases passed all fixed-seed checks. Phase 6 has not started.

| Case | Seed | Baseline | Pair integrity | Preserve | Respond | Decision |
|---|---:|---|---|---|---|---|
| Rapid | 710002 | Pass | Pass | Pass | Fail | Fail |
| Toe | 840001 | Pass | Pass | Fail | Fail | Fail |
| Flight | 830002 | Pass | Pass | Fail | Fail | Fail |

Preserve requires at least 16 valid walks, complete measurements and a target fault in at most 10% of valid walks. Respond requires at least 16 starts with a valid walk, the repair maintained and speed tracking achieved together. Each fit has 20 test starts.

Within a pair, initial parameters and the first rollout excluding rewards must match. The full rollout digests must differ.

| Fit | Status | Walks | Repair maintained | Tracking | Joint | Fault | Unscored |
|---|---|---:|---:|---:|---:|---:|---:|
| Rapid-Preserve | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Toe-Preserve | done | 14 | 14 | 0 | 0 | 0 | 0 |
| Flight-Preserve | done | 15 | 8 | 0 | 0 | 7 | 0 |
| Rapid-Respond | done | 20 | 20 | 0 | 0 | 0 | 0 |
| Toe-Respond | done | 0 | 0 | 0 | 0 | 0 | 0 |
| Flight-Respond | done | 0 | 0 | 0 | 0 | 0 | 0 |

These results apply to three selected cases with one training seed each. Phase 6 requires a separate decision.

[Queue lock](lock.json) · [Full results](results.json) · [Baseline](baseline/summary.json)
