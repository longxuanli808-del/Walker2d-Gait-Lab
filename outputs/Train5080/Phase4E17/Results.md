# Walker2d · Phase 4E.17 results

**One independent toe baseline qualified.** Seed 720003 met the walking and persistent toe criteria on both panels. The result repeated across initial states within this fit. One of three training seeds passed, so the baseline did not meet the cross-seed criterion. No toe repair was trained.

The queue ran from 20:22:06 to 21:14:34 UTC on 16 December 2026 (52 min 28 s). Of 15 scheduled fits, 12 completed and three conditional flight fits were skipped. Training used 72M of a maximum 96M new steps, with no technical failures. All nine classifications were recomputed from the saved rows. Final model and normalization hashes matched the recorded values.

## Independent toe screen at 8M

| Seed | Valid walks on development starts | Toe events among valid walks | Valid walks on endpoint starts | Toe events among valid walks | Decision |
|---|---:|---:|---:|---:|---|
| 720001 | 0/20 | Unassessable | 0/20 | Unassessable | Walking failed |
| 720002 | 20/20 | 0/20 | 20/20 | 0/20 | No persistent toe support |
| 720003 | 20/20 | 20/20 | 20/20 | 20/20 | Qualified source |

For 720003, development starts showed toe support on 20/20, 19/19, 18/18 and 20/20 valid walks at 2M, 4M, 6M and 8M respectively. At the 8M endpoint all 405 evaluable stances across both feet missed the heel-lowering criterion. None of the 20 walks showed rapid short steps or hard landings. In contrast, 720001 completed 18 endpoint trials but failed the upright criterion on every completed trial. The 40 starts for each final policy measure within-fit variability.

## Rapid short steps after a 4M continuation

Both arms started from the same 8M policy, with 20/20 valid source walks affected. Each condition used three continuation seeds. Effects below compare the unchanged continuation (R0) with the edited reward (R1) on speed-matched walks.

| Seed | Walks R0 → R1 out of 20 | Matches | Affected R0 → R1 | Steps/s R0 → R1 | Mean gain in touchdown separation | Screen |
|---|---:|---:|---:|---:|---:|---|
| 710001 | 20 → 18 | 18 | 0 → 0 | 4.72 → 4.46 | 1.75 cm | Missed |
| 710002 | 20 → 19 | 19 | 19 → 0 | 5.10 → 4.43 | 2.83 cm | Missed |
| 710003 | 20 → 20 | 20 | 20 → 0 | 5.28 → 4.51 | 3.20 cm | Missed |

The two latter seeds met the 0.5 steps/s reduction target. Both fell below the 5 cm minimum improvement in forward foot separation at touchdown. For 710001 the symptom also disappeared under the unchanged reward. Against the original source, the edited policies gained 3.83, 3.15 and 2.96 cm, respectively. No seed met the full paired criteria.

## Unsupported time at 8M

| Seed | Valid F0 walks | Mean unsupported time | F1 |
|---|---:|---:|---|
| 730001 | 17/20 | 4.58% | Skipped |
| 730002 | 18/20 | 4.86% | Skipped |
| 730003 | 20/20 | 2.90% | Skipped |

All controls fell below the 5% screening floor. The flight repair effect is unassessed. As an exploratory observation, all 17 valid 730001 walks showed persistent toe support. This seed belongs to the flight screen and is excluded from the planned toe count. A separate evaluation on both toe panels would be needed to consider it as an additional source.

See the [fixed protocol](Protocol.md) and [evaluation data](Evaluations.csv). These are development results. Formal validation, anonymous review and recurrence testing remain separate.
