# Walker2d | Rapid short steps and speed commands

Highest joint count on this panel was **38/40** at **1.25× and 2×**. The 1× reference recorded 18/40. These paired replays use 20 previously examined starts. Confirmation requires fresh starts. The original Phase 5 decision remains unchanged.

## Paired outcomes

| Gain | Walks | Kept | Gap misses | MAE misses | Joint /40 | Slow first /20 | Fast first /20 | Both /20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 38 | 38 | 20 | 0 | **18** | 12 | 6 | 3 |
| 1.25× | 38 | 38 | 0 | 0 | **38** | 19 | 19 | 19 |
| 1.5× | 37 | 37 | 0 | 0 | **37** | 19 | 18 | 18 |
| 2× | 38 | 38 | 0 | 0 | **38** | 19 | 19 | 19 |

Each gain uses both command orders at each start. Walks and kept repairs count trials out of 40. A joint pass requires valid gait, no rapid short steps, mean absolute error (MAE) ≤ 0.15 m/s and fast minus slow speed ≥ 0.15 m/s. Miss counts cover valid walks only and may overlap. The last column counts starts that passed in both orders.

## Speed response and gait changes

| Gain | Slow | Fast | MAE | Gap at 0–1 s | Gap at 1–2 s | Full gap | Walks lost | Walks gained |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1× | 1.2842 | 1.4365 | 0.1018 | 0.1091 | 0.1956 | 0.1523 | 0 | 0 |
| 1.25× | 1.2675 | 1.4682 | 0.0960 | 0.1302 | 0.2712 | 0.2007 | 0 | 0 |
| 1.5× | 1.2697 | 1.4881 | 0.1042 | 0.1146 | 0.3222 | 0.2184 | 1 | 0 |
| 2× | 1.2719 | 1.5262 | 0.1144 | 0.1310 | 0.3776 | 0.2543 | 0 | 0 |

Speed means use valid walks at each gain, in m/s. Each gap compares the same part of the slow and fast command intervals. Walks lost and gained compare matching start and order pairs with 1×. An invalid walk cannot demonstrate a retained repair.

## Interpretation

Among the gains tied for the highest joint count, 1.25× had the lower mean absolute speed error (0.0960 m/s). This is an exploratory preference for a separate confirmation run. No gain was written back to the policy.

At 1.25×, all 38 valid walks met both speed checks and retained the repair. The two incomplete trials came from the same start (62010003). This start terminated at 1.104 seconds at every gain, before the first speed change at 2 seconds. At 1.5×, one additional fast-first trial terminated early.

## Reproducibility

Rapid-Variant used training seed 710002 and the final checkpoint after 6 million additional steps. Only the normalized speed input changed, relative to the 1.30 m/s reference. Each replay used four two-second blocks. The first and last requested 1.30 m/s and the middle blocks requested 1.10 and 1.50 m/s in either order. Panel A reproduced the archived scores for every original 1× trial. Panel B reversed the order at each start. All 160 trials matched the archived initial state hashes. Decisions use unrounded values.

[Trial records](Trials.csv) · [Timing by order](Timing.csv) · [Counts](Counts.csv) · [Run record](results.json)
