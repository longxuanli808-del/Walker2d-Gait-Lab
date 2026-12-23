# Walker2d · Paired gait screening

**p4d01** · 2026-12-15T23:48:02+00:00 · 3 evaluated, 6 validation pairs skipped.

Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.

| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |
|---|---|---:|---:|---:|---:|---:|---|
| cadence | pilot | 7301 | 0/20 | 0/20 | — | — | Below 16 walks in R0 and R1 |
| impact | pilot | 7302 | 18/20 | 0/20 | — | — | Below 16 walks in R1 |
| flight | pilot | 7303 | 0/20 | 0/20 | — | — | Below 16 walks in R0 and R1 |

## Walking checks

The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. The flight recheck alone allows up to 20% for the paired comparison.

| Pair | Arm | Strict walks | Individual checks |
|---|---|---:|---|
| 1 | R0 | 0/20 | lead_ok 0/20, period_ok 0/20, symmetry_ok 0/20 |
| 1 | R1 | 0/20 | ground 0/20, symmetry_ok 0/20 |
| 2 | R0 | 18/20 | symmetry_ok 18/20 |
| 2 | R1 | 0/20 | lead_ok 0/20, period_ok 0/20, symmetry_ok 0/20 |
| 3 | R0 | 0/20 | balanced 0/20, symmetry_ok 0/20 |
| 3 | R1 | 0/20 | lead_ok 0/20, period_ok 0/20, symmetry_ok 0/20 |

## Events within each arm

These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. The cadence and impact studies exclude excess flight by design.

| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |
|---|---|---:|---:|---:|---:|
| 1 | R0 | 0/20 | — | — | — |
| 1 | R1 | 0/20 | — | — | — |
| 2 | R0 | 18/20 | 18/18 | 0/18 | 0/18 |
| 2 | R1 | 0/20 | — | — | — |
| 3 | R0 | 0/20 | — | — | — |
| 3 | R1 | 0/20 | — | — | — |

## Candidate decisions

- Cadence · NOT QUALIFIED
- Impact · NOT QUALIFIED
- Flight · NOT QUALIFIED

A failed pilot stops that candidate. A pass still requires both preselected validation seeds. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.

[Checks](Phase4D-Checks.csv) · [Trials](Phase4D-Episodes.csv) · [Computer use](Phase4D-Compute.csv) · [Rules](Protocol.json)
