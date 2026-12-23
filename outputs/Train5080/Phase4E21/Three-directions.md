# Walker2d · Three repair experiments through Phase 4E.21

**All three targets have a successful development comparison.** Flight passed on all three scheduled seeds. Rapid steps and toe support each passed on two seeds. The third seed had a different limitation in each experiment. The three designs do not support a pooled success rate.

## Development results

Each model faced 20 starts. Valid walks count all attempts that cleared the task's gait criteria. Matched pairs require the same initial state, valid walking in both arms and a speed gap no greater than 0.20 m/s. The minimum is 16 valid walks per arm and 10 pairs. The target column reports affected walks among matched pairs for Rapid and Toe, and mean time without foot support for Flight.

| Target | Seed | Valid walks, control → repair | Pairs | Target, control → repair | Decision |
|---|---:|---:|---:|---|---|
| Rapid | 710001 | 20/20 → 19/20 | 19 | 0/19 → 0/19 | No target in control |
| Rapid | 710002 | 20/20 → 20/20 | 20 | 20/20 → 0/20 | Passed |
| Rapid | 710003 | 20/20 → 20/20 | 20 | 20/20 → 0/20 | Passed |
| Toe | 840001 | 20/20 → 20/20 | 20 | 20/20 → 0/20 | Passed |
| Toe | 841001 | 0/20 → skipped | — | — | Control failed gait |
| Toe | 842001 | 20/20 → 16/20 | 16 | 16/16 → 0/16 | Passed |
| Flight | 830001 | 20/20 → 19/20 | 19 | 13.89% → 4.41% | Passed |
| Flight | 830002 | 20/20 → 20/20 | 20 | 18.35% → 0.31% | Passed |
| Flight | 830003 | 16/20 → 17/20 | 14 | 12.64% → 1.06% | Passed |

## What changed

- **Rapid short steps.** Both arms continued for 4M steps from the same 8M source policy. V3 rewarded greater separation at alternating touchdowns. In the two successful comparisons, cadence fell from 5.10 to 3.95 and 5.28 to 4.10 steps/s. Mean unsupported time rose from 1.67% to 10.56% and 2.09% to 11.43%. Seed 710001 lost the symptom even under the control reward. The three continuations share their starting model.
- **Persistent toe support.** Each control trained from scratch for 8M steps. The two eligible repairs restarted from the same initial weights as their respective controls and trained for the same budget with a heel-lowering reward. All 36 matched walks lost the toe pattern and developed rapid short steps. Seed 842001 reached the minimum walking count after four early endings. The third screened control, 841001, completed all 20 episodes but failed forward placement in every episode.
- **Excessive unsupported time.** Each arm trained for 8M steps from scratch. The repair gradually increased the extra penalty over 2M steps and then held it fixed. Under the same revised detector, the earlier fixed penalty passed on one seed and the gradual version passed on three. For 830001 the toe pattern persisted in all 19 matched pairs. For 830003 it disappeared in all 14 matched pairs. No rapid steps appeared on the 53 matched repair walks.

## Interpretation

The target decisions are separate. Other behaviors are recorded even when the repair passes. These are parallel comparisons between a control and its repair. Recurrence requires seeing the same problem at baseline, its resolution under repair and its return after another edit in the same experiment. The present data cover only the first two observations.

The gait detector was revised after inspecting historical trajectories. Toe controls were selected on the development starts. Flight schedules were compared on reused seeds. A fresh evaluation should keep the criteria fixed, report every seed and distinguish a missing baseline symptom from a failed repair. The 20 starts per model measure variation within that policy.

[All seed metrics](Three-directions.csv) · [Rapid protocol](../Phase4E19/Protocol.md) · [Retrospective gait review](../Phase4E20/Historical-review.md) · [Flight results and toe screening](../Phase4E20/Results.md) · [Toe repairs](Results.md)
