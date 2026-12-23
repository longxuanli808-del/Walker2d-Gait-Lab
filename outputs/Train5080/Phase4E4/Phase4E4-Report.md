# Walker2d · Rapid short steps

Both arms keep the shared bilateral policy and now use PPO early stopping within each rollout. R0 keeps the previous reward. R1 adds a cost for low support. The walking and repair checks are unchanged. This tests the reward contrast within each pair. Comparisons to earlier seeds cannot isolate the individual effects of the training and reward changes.

**p4e04** · 2026-12-16T01:41:19+00:00 · 2 evaluated, 2 planned slots skipped.

Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.

| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |
|---|---|---:|---:|---:|---:|---:|---|
| cadence | pilot | 47401 | 2/20 | 0/20 | — | — | Below 16 walks in R0 and R1 |
| cadence | replication | 48401 | 0/20 | 15/20 | — | — | Below 16 walks in R0 and R1 |

## Walking checks

The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. Both models use the same 11 checks.

| Pair | Arm | Strict walks | Individual checks |
|---|---|---:|---|
| 1 | R0 | 2/20 | alternating 2/20, balanced 2/20, clearance_ok 2/20, drag_ok 2/20, ground 2/20, lead_ok 2/20, low_slip 2/20, pace 2/20, period_ok 2/20, symmetry_ok 2/20, upright 2/20 |
| 1 | R1 | 0/20 | alternating 0/20, balanced 0/20, clearance_ok 0/20, drag_ok 0/20, ground 0/20, lead_ok 0/20, low_slip 0/20, pace 0/20, period_ok 0/20, symmetry_ok 0/20, upright 0/20 |
| 2 | R0 | 0/20 | alternating 0/20, balanced 0/20, clearance_ok 0/20, drag_ok 0/20, ground 0/20, lead_ok 0/20, low_slip 0/20, pace 0/20, period_ok 0/20, symmetry_ok 0/20, upright 0/20 |
| 2 | R1 | 15/20 | symmetry_ok 15/20, alternating 17/20, balanced 17/20, clearance_ok 17/20, drag_ok 17/20, ground 17/20, lead_ok 17/20, low_slip 17/20, pace 17/20, period_ok 17/20, upright 17/20 |

## Events within each arm

These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. No trial above the flight ceiling qualifies for cadence scoring.

| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |
|---|---|---:|---:|---:|---:|
| 1 | R0 | 2/20 | 0/2 | 0/2 | 0/2 |
| 1 | R1 | 0/20 | — | — | — |
| 2 | R0 | 0/20 | — | — | — |
| 2 | R1 | 15/20 | 1/15 | 0/15 | 0/15 |

## Comparison by start

A trial must pass the entire walking screen before contributing a target label. Cadence must exceed 5 steps/s and median forward lead at landing must be under 30 cm on the same trial. Decisions use unrounded values. The figures below are arithmetic means over matched starts. A missing value means no match.

| Seed | Arm | Matched | Speed (m/s) | Steps/s | Forward lead (cm) | Weaker foot (%) | Unsupported (%) | New hard landings |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 47401 | R0 | 0 | — | — | — | — | — | — |
| 47401 | R1 | 0 | — | — | — | — | — | — |
| 48401 | R0 | 0 | — | — | — | — | — | — |
| 48401 | R1 | 0 | — | — | — | — | — | — |

[Matched metrics](Phase4E4-Matched.csv)

## PPO optimization

Each 2M fit collects 313 rollouts. For each rollout the optimizer stops early when its minibatch estimate of KL exceeds 0.0225. An abbreviated update uses fewer minibatches than planned. All counts use actual Adam steps. Environment step budgets stay fixed.

| Training seed | Arm | Rollouts | Abbreviated updates | Adam steps | Maximum steps | Median logged KL |
|---|---|---:|---:|---:|---:|---:|
| 47401 | R0 | 313 | 181 | 47129 | 78130 | 0.01226 |
| 47401 | R1 | 313 | 156 | 50371 | 78130 | 0.01232 |
| 48401 | R0 | 313 | 160 | 50284 | 78130 | 0.01221 |
| 48401 | R1 | 313 | 116 | 58217 | 78130 | 0.01118 |

## Candidate decisions

- Cadence · NOT QUALIFIED

The pilot and replication each run for 2M steps per arm. Both must pass independently to begin the 10M validations. Both validation seeds must also pass. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.

[Checks](Phase4E4-Checks.csv) · [Trials](Phase4E4-Episodes.csv) · [Computer use](Phase4E4-Compute.csv) · [Rules](Protocol.json)
