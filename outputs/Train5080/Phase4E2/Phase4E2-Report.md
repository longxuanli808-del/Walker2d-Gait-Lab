# Walker2d · Rapid short steps

**p4e02** · 2026-12-16T00:36:04+00:00 · 2 evaluated, 2 planned slots skipped.

Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.

| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |
|---|---|---:|---:|---:|---:|---:|---|
| cadence | pilot | 27401 | 0/20 | 20/20 | — | — | Below 16 walks in R0 |
| cadence | extension | 28401 | 19/20 | 18/20 | 0/17 | 0/17 | Diagnostic only. Baseline event rate below 30% |

## Walking checks

The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. Both models use the same 11 checks.

| Pair | Arm | Strict walks | Individual checks |
|---|---|---:|---|
| 1 | R0 | 0/20 | period_ok 0/20, symmetry_ok 0/20, alternating 14/20, balanced 14/20, clearance_ok 14/20, drag_ok 14/20, ground 14/20, lead_ok 14/20, low_slip 14/20, pace 14/20, upright 14/20 |
| 1 | R1 | 20/20 | none |
| 2 | R0 | 19/20 | alternating 19/20, balanced 19/20, clearance_ok 19/20, drag_ok 19/20, ground 19/20, lead_ok 19/20, low_slip 19/20, pace 19/20, period_ok 19/20, symmetry_ok 19/20, upright 19/20 |
| 2 | R1 | 18/20 | alternating 18/20, balanced 18/20, clearance_ok 18/20, drag_ok 18/20, ground 18/20, lead_ok 18/20, low_slip 18/20, pace 18/20, period_ok 18/20, symmetry_ok 18/20, upright 18/20 |

## Events within each arm

These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. No trial above the flight ceiling qualifies for cadence scoring.

| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |
|---|---|---:|---:|---:|---:|
| 1 | R0 | 0/20 | — | — | — |
| 1 | R1 | 20/20 | 0/20 | 0/20 | 0/20 |
| 2 | R0 | 19/20 | 0/19 | 0/19 | 0/19 |
| 2 | R1 | 18/20 | 0/18 | 0/18 | 0/18 |

## Candidate decisions

- Cadence · NOT QUALIFIED

A failed pilot stops confirmation. Any diagnostic retest stays separate. A pass still requires both preselected validation seeds. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.

[Checks](Phase4E2-Checks.csv) · [Trials](Phase4E2-Episodes.csv) · [Computer use](Phase4E2-Compute.csv) · [Rules](Protocol.json)
