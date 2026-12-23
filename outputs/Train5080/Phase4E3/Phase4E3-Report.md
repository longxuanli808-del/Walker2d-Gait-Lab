# Walker2d · Rapid short steps

Exploratory baseline intervention. Only the R0 alternating-step bonus was revised. R1 and walking criteria are fixed. This tests a designed fault, without a new reward edit or recurrence test.

**p4e03** · 2026-12-16T00:53:36+00:00 · 2 evaluated, 2 planned slots skipped.

Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.

| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |
|---|---|---:|---:|---:|---:|---:|---|
| cadence | pilot | 37401 | 16/20 | 0/20 | — | — | Below 16 walks in R1 |
| cadence | extension | 38401 | 0/20 | 0/20 | — | — | Diagnostic only. Below 16 walks in R0 and R1 |

## Walking checks

The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. Both models use the same 11 checks.

| Pair | Arm | Strict walks | Individual checks |
|---|---|---:|---|
| 1 | R0 | 16/20 | alternating 16/20, balanced 16/20, clearance_ok 16/20, drag_ok 16/20, ground 16/20, lead_ok 16/20, low_slip 16/20, pace 16/20, period_ok 16/20, symmetry_ok 16/20, upright 16/20 |
| 1 | R1 | 0/20 | ground 0/20 |
| 2 | R0 | 0/20 | alternating 0/20, balanced 0/20, clearance_ok 0/20, drag_ok 0/20, ground 0/20, lead_ok 0/20, low_slip 0/20, pace 0/20, period_ok 0/20, symmetry_ok 0/20, upright 0/20 |
| 2 | R1 | 0/20 | clearance_ok 0/20, drag_ok 0/20, ground 0/20, period_ok 0/20, symmetry_ok 0/20 |

## Events within each arm

These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. No trial above the flight ceiling qualifies for cadence scoring.

| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |
|---|---|---:|---:|---:|---:|
| 1 | R0 | 16/20 | 16/16 | 0/16 | 0/16 |
| 1 | R1 | 0/20 | — | — | — |
| 2 | R0 | 0/20 | — | — | — |
| 2 | R1 | 0/20 | — | — | — |

## Comparison by start

A trial must pass the entire walking screen before contributing a target label. Cadence must exceed 5 steps/s and median forward lead at landing must be under 30 cm on the same trial. Decisions use unrounded values. The figures below are arithmetic means over matched starts. A missing value means no match.

| Seed | Arm | Matched | Speed (m/s) | Steps/s | Forward lead (cm) | Weaker foot (%) | Unsupported (%) | New hard landings |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 37401 | R0 | 0 | — | — | — | — | — | — |
| 37401 | R1 | 0 | — | — | — | — | — | — |
| 38401 | R0 | 0 | — | — | — | — | — | — |
| 38401 | R1 | 0 | — | — | — | — | — | — |

[Matched metrics](Phase4E3-Matched.csv)

## Candidate decisions

- Cadence · NOT QUALIFIED

A failed pilot stops confirmation. Any diagnostic retest stays separate. A pass still requires both preselected validation seeds. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.

[Checks](Phase4E3-Checks.csv) · [Trials](Phase4E3-Episodes.csv) · [Computer use](Phase4E3-Compute.csv) · [Rules](Protocol.json)
