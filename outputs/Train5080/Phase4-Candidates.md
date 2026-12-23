# Phase 4 candidate register

16 December 2026 · Walker2d-v5 · Three exploratory cases selected for replication

The project selected the original 8M comparison for case 3 after reviewing multiple checkpoints. The original reports and their prespecified outcomes remain unchanged. This register records the selection only. No case has completed independent replication under the updated plan.

| Case | Pilot evidence | Validation work |
|---|---|---|
| 1. Rapid short steps | [4E.7](Phase4E7/Phase4E7-Report.md) B and C at 8M showed 19/19 and 0/19 events in matched walks. The study also used a separate frozen 2M reference. | Specify the exact reward pair and equal training budgets before replication. |
| 2. Persistent toe posture | [4E.12](Phase4E12/Phase4E12-Report.md) V3 to V4 showed 16/16 and 0/16 events on matched held-out walks. V3 passed 19/20 held-out starts but only 13/20 development starts. | Recheck starting gait eligibility. Compare V4 with an unchanged continuation from the same source and with the same added budget. The historical H branch changed rewards. |
| 3. Reduced unsupported time | [4E.14](Phase4E14/Phase4E14-Report.md) original 8M R0 and R1. Both used learning rate 0.0003, training seed 37401 and the same development starts. | Prespecify the continuous reduction required for replication. Retain the historical 10% event indicator and full gait checks. |

## Selected 8M pair

R0 comes from 4E.14 and R1 from 4E.13. Each resumed from its own 2M model. The 4E.15 lower learning rate experiment is a separate stability study.

R0 passed 16/20 walking trials and R1 passed 20/20. Of 16 same-start pairs with speeds within 0.20 m/s, all 16 had less unsupported time under R1. The paired means were 8.9393% and 0.1571% of the scored seven seconds. The difference was 8.7821 percentage points, a 98.24% decrease relative to the R0 mean. Neither arm had a matched walk above 10%. The prior binary screen therefore remains unmet. These are development results from one training seed.

[Paired scores](Phase4E14/Phase4E14-Pairs.csv) · [Trials](Phase4E14/Phase4E14-Trials.csv) · [Select 8M in the replay](Phase4E14/Replay.html)

| Arm | Artifact | SHA-256 |
|---|---|---|
| R0 | [model](../../work/train5080/p4e14/archive/checkpoints/p4e14/flight0-37401/step-8000000.zip) | `093f7660b77d1d7cf81e6c4141866c2f069de8ca37850123506e9b9ae69d9091` |
| R0 | [norm](../../work/train5080/p4e14/archive/checkpoints/p4e14/flight0-37401/step-8000000.pkl) | `009abf18a9dcbbd5b48cfa4a1090e28624804cbb1534ec45b67c38c7fd87da37` |
| R1 | [model](../../work/train5080/p4e13/archive/checkpoints/p4e13/flight1-37401/step-8000000.zip) | `d17db0f41fabf168ad525392d4818fe52230b413422c6ea1930d4ce2a689fb01` |
| R1 | [norm](../../work/train5080/p4e13/archive/checkpoints/p4e13/flight1-37401/step-8000000.pkl) | `ebb7140fee08e6620db0475b0f50443b1bc32fa1218fb43908799d8e7e9886c6` |

## Before Phase 5

1. Record the training budgets, eligibility rules, evaluation starts, new training seeds and analysis criteria before fitting. Document changes from the [earlier 4D criteria](Phase5/Study-Design.md). Keep the continuous endpoint separate from the original event threshold. Define how to handle a near-zero reference difference before scoring recurrence.
2. Replicate each pair under the same conditions within each new training seed. Keep all attempts, including failed walks. Twenty starts for one policy measure variation across starts only.
3. Review anonymized paired clips and foot contacts independently of reward editing. Resolve disagreements and document which cases qualify before lifting them into the next stage.
