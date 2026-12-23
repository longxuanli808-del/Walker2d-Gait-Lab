# Walker2d · 4E.24 development screen

**Stopped after screening.** The researcher requested a review before validation. The supervisor completed 4E.24 and the hold marker blocked 4E.25 before any validation job started. The original plan and automatic rankings remain in the archive. This decision supersedes the automatic handoff in that plan.

Sixteen models ran for 4 million steps each. There were 320 evaluation trials and 10 comparisons. Each track used two training seeds. Within each seed the two Rapid comparisons share R3 and the two Flight comparisons share F0. The comparisons within a seed are dependent.

## Screening outcomes

Each side needs 16 valid walks out of 20. At least 10 starts must have valid walks on both sides with speeds within 0.20 m/s. The table identifies which side fell short and suppresses effect estimates for ineligible comparisons.

| Track | Seed | Control → repair | Walks /20 | Matches | Outcome |
|---|---:|---|---:|---:|---|
| Rapid | 2410101 | R0 → R3 | 19 → 17 | 16 | Too few affected control walks |
| Rapid | 2410101 | RB → R3 | 0 → 17 | 0 | Control below 16 walks |
| Rapid | 2411101 | R0 → R3 | 20 → 2 | 2 | Repair below 16 walks |
| Rapid | 2411101 | RB → R3 | 5 → 2 | 0 | Control and Repair below 16 walks |
| Toe | 2420101 | T0 → T2 | 15 → 20 | 15 | Control below 16 walks |
| Toe | 2421101 | T0 → T2 | 0 → 0 | 0 | Control and Repair below 16 walks |
| Flight | 2430101 | F0 → F1 | 0 → 20 | 0 | Control below 16 walks |
| Flight | 2430101 | F0 → F2 | 0 → 20 | 0 | Control below 16 walks |
| Flight | 2431101 | F0 → F1 | 19 → 0 | 0 | Repair below 16 walks |
| Flight | 2431101 | F0 → F2 | 19 → 19 | 18 | Low baseline (4.384% → 0.016%) |

Of 18 speed-matched starts for seed 2431101, 1 exceeded 10% unsupported time before the change and 0 afterward. Mean unsupported time fell by 4.368 percentage points (99.64% relative). The control mean was below 5%, so even removing all unsupported time could not meet the prespecified five-percentage-point reduction.

## Models below the walking threshold

Early stops and full-length trials are counted separately. Several checks can fail on one completed trial.

| Seed | Arm | Valid | Early stops | Completed with invalid gait | Failed checks on completed trials |
|---:|---|---:|---:|---:|---|
| 2410101 | RB | 0 | 0 | 20 | upright=20 |
| 2411101 | R3 | 2 | 18 | 0 | — |
| 2411101 | RB | 5 | 8 | 7 | upright=7 |
| 2420101 | T0 | 15 | 5 | 0 | — |
| 2421101 | T0 | 0 | 13 | 7 | symmetry_ok=7 |
| 2421101 | T2 | 0 | 0 | 20 | upright=20, drag_ok=6, symmetry_ok=20 |
| 2430101 | F0 | 0 | 1 | 19 | drag_ok=19, period_ok=1, clearance_ok=19 |
| 2431101 | F1 | 0 | 20 | 0 | — |

[Stop verification](Stop-check.json) · [Original protocol](Protocol.md) · [Run lock](lock.json) · [Numerical records](results.json)

## Audit details

The independent scalar check reproduced the walk classifications, same-start speed matches and decisions. Each policy used 20 starts. Shared arms contribute one evaluation panel each.

| Comparison | Unmet checks |
|---|---|
| 2410101-R0-R3 | baseline_present, matched_baseline, cadence_drop, lead_gain |
| 2410101-RB-R3 | reference_walk, enough_pairs, baseline_present, matched_baseline, residual, cadence_drop, lead_gain |
| 2420101-T0-T2 | reference_walk, baseline_present, matched_baseline |
| 2430101-F0-F1 | reference_walk, enough_pairs, absolute_drop, relative_drop |
| 2430101-F0-F2 | reference_walk, enough_pairs, absolute_drop, relative_drop |
| 2411101-R0-R3 | repair_walk, enough_pairs |
| 2411101-RB-R3 | reference_walk, repair_walk, enough_pairs, baseline_present, matched_baseline, residual, cadence_drop, lead_gain |
| 2421101-T0-T2 | reference_walk, repair_walk, enough_pairs, baseline_present, matched_baseline, residual |
| 2431101-F0-F1 | repair_walk, enough_pairs, strict_repair, absolute_drop, relative_drop |
| 2431101-F0-F2 | absolute_drop |

[Training checks](Training-checks.csv) · [Gait checks](Gait-checks.csv) · [Screening trials](Validation-trials.csv) · [Matched pairs](Matched-pairs.csv) · [Comparisons](Comparisons.csv)
