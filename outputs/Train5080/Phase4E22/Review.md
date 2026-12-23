# Walker2d · Phase 4E.22 · Held-out replication

Ran 17 fits for 112,000,000 new transitions in 1:24:29. Recomputed scores for 360 stored evaluation trajectories, including the shared rapid-step source. Each track requires all three prespecified pairs to pass.

| Direction | Passed | Numerical decision |
|---|---:|---|
| Rapid | 0/3 | Did not clear |
| Toe | 1/3 | Did not clear |
| Flight | 1/3 | Did not clear |

## Seed results

Walk counts use all 20 starts per arm. Pairs require the same start and at most 0.20 m/s difference in mean speed. Paired outcomes show affected counts for rapid short steps and toe support, or mean unsupported time for flight. Missing comparisons yield no estimate.

| Seed | Direction | Control walks | Repair walks | Pairs | Control to repair | Status |
|---:|---|---:|---:|---:|---|---|
| 910101 | Rapid | 18/20 | 20/20 | 18 | 0/18 → 0/18 | no baseline |
| 911101 | Rapid | 19/20 | 20/20 | 19 | 0/19 → 0/19 | no baseline |
| 912101 | Rapid | 20/20 | 20/20 | 20 | 0/20 → 0/20 | no baseline |
| 920101 | Toe | 20/20 | Skipped | — | — | no baseline |
| 921101 | Toe | 20/20 | 20/20 | 20 | 20/20 → 0/20 | passed |
| 922101 | Toe | 18/20 | 0/20 | — | — | gait failed |
| 930101 | Flight | 14/20 | 20/20 | 14 | 0.41% → 1.02% | gait failed |
| 931101 | Flight | 20/20 | 19/20 | 19 | 4.53% → 13.11% | low baseline |
| 932101 | Flight | 20/20 | 20/20 | 20 | 8.85% → 2.14% | passed |

## Reasons for unsuccessful comparisons

- 910101 · no baseline · baseline present, matched baseline
- 911101 · no baseline · baseline present, matched baseline
- 912101 · no baseline · baseline present, matched baseline, cadence drop
- 920101 · no baseline · Control had 20 walks, 0 affected and 0 unscored. T1 skipped.
- 922101 · gait failed · repair walk, enough pairs, matched baseline, residual
- 930101 · gait failed · reference walk, absolute drop, relative drop
- 931101 · low baseline · strict repair, absolute drop, relative drop

## Secondary outcomes on matched walks

| Seed | Rapid events | Persistent toe events | Unsupported time | Hard landings |
|---:|---:|---:|---:|---:|
| 910101 | 0 → 0 | 0 → 0 | 3.87% → 9.83% | 0 → 0 |
| 911101 | 0 → 0 | 0 → 0 | 0.73% → 11.37% | 0 → 0 |
| 912101 | 0 → 0 | 0 → 0 | 1.89% → 11.40% | 0 → 0 |
| 921101 | 0 → 20 | 20 → 0 | 7.82% → 0.51% | 0 → 0 |
| 930101 | 0 → 0 | 0 → 0 | 0.41% → 1.02% | 0 → 14 |
| 931101 | 19 → 0 | 0 → 19 | 4.53% → 13.11% | 0 → 0 |
| 932101 | 0 → 0 | 20 → 20 | 8.85% → 2.14% | 0 → 0 |

The rapid comparison tests new continuations of one shared source. Toe repair is conditional on a qualifying control. Other behaviors are recorded separately from the target. The 20 starts for each model are repeated measurements. The numerical check covers three training seeds per direction. It leaves anonymized visual review separate. No R2 intervention was performed.

[Audit record](Verified.json) · [Run lock](Lock.json) · [Protocol](Protocol.md)

## Independent checks

The Mac audit independently reconstructed trial labels, speed matching and all nine decisions from the archived records.

[Training checks](Training-checks.csv) · [Gait checks](Gait-checks.csv) · [Validation trials](Validation-trials.csv) · [Matched pairs](Matched-pairs.csv) · [Comparisons](Comparisons.csv) · [Rapid source](Rapid-source.csv)
