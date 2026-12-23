# Walker2d · Baseline reliability under two PPO stopping rules

**Phase 4E.5** · 2 of 2 pairs evaluated · 2026-12-16T02:34:16+00:00

Each row represents a CPU fit from scratch using the frozen 4E.4 baseline reward. A disables early stopping and B sets target KL to 0.015. Each pair shares the training seed, starting weights and 20 evaluation starts. The two pairs reuse the original 4E.4 baseline seeds and evaluation sets. The comparison is exploratory.

## Primary endpoints

The screen requires at least 16 walking passes in 20 trials and rapid short steps in at least 30% of walking passes on each seed separately. A valid event requires over 5 verified steps/s and median lead below 30 cm. A dash means the model had no qualifying walks. Walking with a fault per 20 starts is a joint count. No repair or recurrence is tested.

| Seed | KL stop | Complete | Walks | Walks with fault / all | Fault / walks | Screen | Median duration (s) |
|---|---|---:|---:|---:|---:|---|---:|
| 47401 | off | 20/20 | 20/20 | 20/20 | 20/20 | met | 8.000 |
| 47401 | on | 2/20 | 2/20 | 0/20 | 0/2 | missed | 1.064 |
| 48401 | off | 2/20 | 2/20 | 0/20 | 0/2 | missed | 1.240 |
| 48401 | on | 0/20 | 0/20 | 0/20 | — | missed | 1.088 |

The two policies for each seed had equal initial parameter hashes and equal recorded rollout hashes through the first abbreviated update (up to ten recorded rollouts). Shared walking passes within 0.20 m/s are provided separately for context.

KL off **baseline screen missed** · KL on **baseline screen missed**

## Foot separation

Maximum absolute horizontal distance between foot centers, computed for each trajectory including initial and terminal poses. The table shows median maxima within each outcome. Short episodes have less time to develop separation. This descriptive check cannot change eligibility.

| Seed | KL stop | Early endings | Median max (cm) | Full episodes | Median max (cm) |
|---|---|---:|---:|---:|---:|
| 47401 | off | 0 | — | 20 | 23.06 |
| 47401 | on | 18 | 0.34 | 2 | 22.63 |
| 48401 | off | 18 | 0.54 | 2 | 29.48 |
| 48401 | on | 20 | 0.46 | 0 | — |

## Optimization and provenance

All fits use 128 environments and 313 iterations. A full budget permits 78,130 optimizer steps per fit. Stopping early affects only the remainder of the current optimization pass. The first shortened update column gives the environment step count. The historical comparison checks deterministic evaluation arrays against the archived 4E.4 R0 policy on the same 20 starts.

| Seed | KL stop | Adam steps | Short updates | First shortened update | Peak sampled RAM for job (GiB) | Historical trace equality |
|---|---|---:|---:|---:|---:|---|
| 47401 | off | 78,130 | 0 | — | 1.10 | — |
| 47401 | on | 47,129 | 181 | 25600 | 1.10 | identical |
| 48401 | off | 78,130 | 0 | — | 1.10 | — |
| 48401 | on | 50,284 | 160 | 32000 | 1.10 | identical |

Training seeds are the independent units. Evaluation starts on the same fit are repeated measures. The original paired repair requirements still apply in any future repair study.

[Design](Protocol.json) · [Starts](Phase4E5-Episodes.csv) · [Pairs](Phase4E5-Pairs.csv) · [Walking checks](Phase4E5-Checks.csv) · [Optimization](Phase4E5-Compute.csv)
