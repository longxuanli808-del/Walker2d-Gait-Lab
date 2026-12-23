# Walker2d · Unsupported time on new starts

The earlier repair for training seed **610002** still met the numerical criteria on a new set of starts. It reduced unsupported time on all 16 matched walks. The other two training seeds did not meet all criteria. Across the three newer baselines, none of the four sampled checkpoints per seed had both at least 16 valid walks and mean unsupported time of at least 5%.

## Phase 4E.16 · Fixed 8M policies

Both arms were evaluated on the same 20 new initial states. A pair requires two valid walks and a speed difference no greater than 0.20 m/s. Means below use only matched walks. All 20 starts remain in each walking denominator.

| Training seed | F0 walks | F1 walks | Matched | F0 mean | F1 mean | Drop in percentage points | Decision on new starts |
|---|---:|---:|---:|---:|---:|---:|---|
| 610001 | 20/20 | 0/20 | 0 | — | — | — | Repair walks failed |
| 610002 | 19/20 | 17/20 | 16 | 7.34% | 0.47% | 6.87 | Passed |
| 610003 | 15/20 | 19/20 | 14 | 3.69% | 0.00% | 3.69 | Too few control walks and insufficient absolute reduction |

On the original starts, 610002 had 18/20 valid walks per arm and 16 matched walks. Its paired mean fell from 7.67% to 0.58% (92.46% relative reduction). The new paired reduction was 93.62%. This checks sensitivity to initial conditions for an existing pair. It adds no training seeds.

## Phase 4E.17 · Original reward only

Each cell reports mean unsupported time among valid walks, followed by the number of valid walks out of 20. An em dash means no valid walks. These are separate checkpoint means. The set of valid walks can change over training.

| Seed | 2M | 4M | 6M | 8M |
|---|---|---|---|---|
| 730001 | 2.48% (19) | 2.81% (19) | — (0) | 4.71% (17) |
| 730002 | — (0) | — (0) | 4.68% (20) | 4.74% (19) |
| 730003 | 1.83% (20) | 2.17% (20) | 3.27% (19) | 2.85% (20) |

In a within-start check on speed-matched walks, 730001 increased from 2.54% to 4.73% between 2M and 8M (16 pairs). Seed 730003 increased from 1.83% to 2.85% (20 pairs). Seed 730002 had no valid 2M walks. Its 19 matched walks at 6M and 8M averaged 4.67% and 4.74%. The results do not support a common late decline in unsupported time. No F1 was trained for these seeds.

## Scope and checks

Diagnostic replay only. No policy updates, changes to the original decisions, or new reward functions. All 18 stored policies used the same new start IDs 1740000–1740019, distinct from the original endpoint panels. The 360 evaluation rows exclude nine repeated calibration trials. One archived start for each 8M policy reproduced its initial state hash, duration, walking decision, speed, unsupported time and event label. Policy and normalization files matched the archived SHA-256 values.

The replay used deterministic actions and the same walking and contact checks as [the protocol](Protocol.md). Unsupported time measures intervals without qualifying foot support over the final seven seconds of each valid eight-second walk. The 5% baseline screen in Phase 4E.17 and the 5 percentage point paired improvement requirement answer different questions. These diagnostics cannot establish whether a training-versus-evaluation performance gap widened. Results cover the same simulator and reset distribution.

[Trial records](Flight-recheck.csv) · [Original Phase 4E.16 results](../Phase4E16/Results.md) · [Original Phase 4E.17 results](Results.md)
