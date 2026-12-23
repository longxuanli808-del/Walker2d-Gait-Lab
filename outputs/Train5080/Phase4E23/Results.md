# Walker2d · 4E.23 checkpoint review

The training host reproduced all 17 terminal panels exactly. It verified the model and normalization files against the 4E.22 archive and replayed 56 checkpoints on their original 20 starts. All 1,120 trajectories entered the review. Repeated checkpoints share the same training lineage.

| Direction | Observation at intermediate checkpoints | Implication for the screen |
|---|---|---|
| Rapid | After 2M additional steps, the three controls showed 1/20, 20/20 and 0/20 affected walks. At 4M, no valid control walk met the target definition. All three V3 models had 20 valid walks without the symptom at both checkpoints. | Shortening training alone did not give a reliable control. Screen independent control policies while retaining the V3 repair. |
| Toe | Seed 921101 passed all four paired screens. Seed 922101 had zero valid repair walks at every snapshot, including 2M. Control 920101 had no toe events at any snapshot. | Test a gradual, lower stance bonus and sustained heel lowering. |
| Flight | Seed 932101 passed at all four snapshots. Control 930101 never reached 16 valid walks. Seed 931101 had more unsupported time after the edit at all four snapshots. | Test a reduced common airborne cost and compare two doses of the added support penalty. |

The original 4E.22 endpoints stand. These retrospective comparisons inform development only. The toe comparison for 920101 remains unavailable. A missing estimate carries no evidence of resolution.

[Checkpoint summaries](Checkpoints.csv) · [Matched results](Paired.csv) · [Protocol](Protocol.md)
