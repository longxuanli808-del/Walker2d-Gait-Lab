# Checkpoint diagnostic | Common starts

This post hoc test replays already fitted policies on 20 new common starts. It uses exactly the locked walking and cadence checks. It is excluded from all advancement decisions. The training budget is 2M steps per arm for each seed. A difference between seeds is descriptive. Two fits cannot establish its frequency.

| Seed | Budget | Arm | Full | Walks | Rapid short steps / walks | Speed in full trials (m/s) | Unsupported share in full trials |
|---|---|---|---:|---:|---:|---:|---:|
| 47401 | 2M | R0 | 5/20 | 5/20 | 0/5 | 1.310 | 0.34% |
| 47401 | 2M | R1 | 0/20 | 0/20 | — | — | — |
| 48401 | 2M | R0 | 0/20 | 0/20 | — | — | — |
| 48401 | 2M | R1 | 17/20 | 16/20 | 1/16 | 1.322 | 0.12% |

Each row describes one model evaluated repeatedly. The same 20 initial position and velocity hashes were verified across all four rows. Complete trials include walking failures. The symptom is unassessable without a walking pass.

[Trial data](Episodes.csv) · [Diagnostic plan](Design.json) · [Recorded states, actions and force data](Traces.zip) · [Primary results](../Phase4E4-Report.md)
