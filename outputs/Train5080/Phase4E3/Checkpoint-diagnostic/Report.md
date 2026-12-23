# Checkpoint diagnostic | Common starts

This post hoc test replays already fitted policies on 20 new common starts. It uses exactly the locked walking and cadence checks. It is excluded from all advancement decisions. The first two rows for each seed at 2M steps allow a comparison across training seeds. Only seed 38401 has a 4M checkpoint. A difference between seeds is descriptive. Two fits cannot establish its frequency.

| Seed | Budget | Arm | Full | Walks | Rapid short steps / walks | Speed in full trials (m/s) | Unsupported share in full trials |
|---|---|---|---:|---:|---:|---:|---:|
| 37401 | 2M | R0 | 18/20 | 18/20 | 18/18 | 1.345 | 3.17% |
| 37401 | 2M | R1 | 20/20 | 0/20 | — | 1.301 | 11.77% |
| 38401 | 2M | R0 | 13/20 | 13/20 | 0/13 | 1.349 | 6.85% |
| 38401 | 2M | R1 | 20/20 | 0/20 | — | 0.829 | 11.61% |
| 38401 | 4M | R0 | 1/20 | 1/20 | 0/1 | 1.303 | 8.43% |
| 38401 | 4M | R1 | 20/20 | 0/20 | — | 1.079 | 17.09% |

Each row describes one model evaluated repeatedly. The same 20 initial position and velocity hashes were verified across all six rows. Complete trials include walking failures. The symptom is unassessable without a walking pass.

[Trial data](Episodes.csv) · [Diagnostic plan](Design.json) · [Recorded states, actions and force data](Traces.zip) · [Primary results](../Phase4E3-Report.md)
