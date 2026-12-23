# Walker2d · Rapid short steps

**p4e01** · 2026-12-16T00:22:47+00:00 · 2 evaluated, 2 planned slots skipped.

Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.

| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |
|---|---|---:|---:|---:|---:|---:|---|
| cadence | pilot | 17401 | 0/20 | 0/20 | — | — | Below 16 walks in R0 and R1 |
| cadence | extension | 18401 | 0/20 | 20/20 | — | — | Diagnostic only. Below 16 walks in R0 |

## Walking checks

The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. Both models use the same 11 checks.

| Pair | Arm | Strict walks | Individual checks |
|---|---|---:|---|
| 1 | R0 | 0/20 | balanced 0/20, ground 0/20 |
| 1 | R1 | 0/20 | symmetry_ok 0/20, ground 2/20, period_ok 2/20, drag_ok 13/20, lead_ok 17/20 |
| 2 | R0 | 0/20 | alternating 0/20, balanced 0/20, clearance_ok 0/20, ground 0/20, period_ok 0/20, symmetry_ok 0/20, lead_ok 2/20, drag_ok 19/20 |
| 2 | R1 | 20/20 | none |

## Events within each arm

These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. No trial above the flight ceiling qualifies for cadence scoring.

| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |
|---|---|---:|---:|---:|---:|
| 1 | R0 | 0/20 | — | — | — |
| 1 | R1 | 0/20 | — | — | — |
| 2 | R0 | 0/20 | — | — | — |
| 2 | R1 | 20/20 | 0/20 | 0/20 | 0/20 |

## Candidate decisions

- Cadence · NOT QUALIFIED

A failed pilot stops confirmation. Any diagnostic retest stays separate. A pass still requires both preselected validation seeds. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.

[Checks](Phase4E-Checks.csv) · [Trials](Phase4E-Episodes.csv) · [Computer use](Phase4E-Compute.csv) · [Rules](Protocol.json)
