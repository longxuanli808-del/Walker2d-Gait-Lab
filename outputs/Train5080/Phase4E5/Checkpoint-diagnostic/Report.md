# Checkpoint diagnostic | Common starts

This secondary test replays already fitted policies on 20 new common starts. It uses exactly the locked walking and cadence checks. It is excluded from all advancement decisions. The training budget is 2M steps per arm for each seed. A difference between seeds is descriptive. Two fits cannot establish its frequency.

| Seed | Budget | KL stop | Full | Walks | Rapid short steps / walks | Speed in full trials (m/s) | Unsupported share in full trials |
|---|---|---|---:|---:|---:|---:|---:|
| 47401 | 2M | off | 20/20 | 20/20 | 20/20 | 1.418 | 0.66% |
| 47401 | 2M | on | 2/20 | 2/20 | 0/2 | 1.310 | 0.19% |
| 48401 | 2M | off | 6/20 | 6/20 | 0/6 | 1.328 | 0.00% |
| 48401 | 2M | on | 0/20 | 0/20 | — | — | — |

Each row describes one model evaluated repeatedly. The same 20 initial position and velocity hashes were verified across all four rows. Complete trials include walking failures. The symptom is unassessable without a walking pass.

[Trial data](Episodes.csv) · [Diagnostic plan](Design.json) · [Recorded states, actions and force data](Traces.zip) · [Primary results](../Phase4E5-Report.md)
