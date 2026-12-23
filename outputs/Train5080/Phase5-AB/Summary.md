# Walker2d · Extending speed adaptation

Six paired continuations added 12 million steps in 0:09:33, including endpoint checks. Each direction uses a single selected training seed. The 20 evaluation starts are repeated trials per policy.

- **Rapid short steps** · Held. Neither arm reached 16 joint successes.
- **Persistent toe support** · Held. Neither arm reached 16 joint successes.
- **Excessive flight** · Eligible via B

## Endpoint results

Start is a diagnostic replay of the frozen 2M Respond policy on the same new starts as A and B. Each arm resumed that policy for 2M more steps. A kept the original error cost. B used 1.5 times that cost with the same command, posture and gait terms. Only A and B determine eligibility.

| Case | Policy | Walk /20 | Repair kept /20 | Speed MAE | Fast − slow | Joint /20 |
|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | Start | 20 | 20 | 0.1253 | 0.0154 | 0 |
| Rapid short steps | A | 19 | 19 | 0.1261 | 0.0399 | 0 |
| Rapid short steps | B | 19 | 19 | 0.1327 | 0.0221 | 0 |
| Persistent toe support | Start | 19 | 19 | 0.1109 | 0.0561 | 0 |
| Persistent toe support | A | 20 | 20 | 0.1228 | 0.0495 | 0 |
| Persistent toe support | B | 20 | 20 | 0.1109 | 0.0688 | 0 |
| Excessive flight | Start | 20 | 20 | 0.1082 | 0.0766 | 0 |
| Excessive flight | A | 20 | 20 | 0.0951 | 0.1243 | 0 |
| Excessive flight | B | 20 | 20 | 0.0855 | 0.1610 | 19 |

Joint success requires valid gait, no original target event, speed MAE ≤ 0.15 m/s and fast minus slow ≥ 0.15 m/s on the same trial. The threshold is 16 successes out of 20. Speed means use valid walks only. Invalid walks provide no evidence of repair retention.

## Within-start differences

| Case | Comparison | Valid pairs | Change in speed response (m/s) |
|---|---|---:|---:|
| Rapid short steps | A − Start | 19 | 0.0241 |
| Rapid short steps | B − A | 19 | -0.0178 |
| Persistent toe support | A − Start | 19 | -0.0064 |
| Persistent toe support | B − A | 20 | 0.0193 |
| Excessive flight | A − Start | 20 | 0.0477 |
| Excessive flight | B − A | 20 | 0.0367 |

The two policies must both walk validly on a given start to enter a paired mean. A minus Start describes the added training. B minus A compares tracking strengths at the same budget. Differences apply only to the selected cases.

## Timing of the response

| Case | Policy | Slow speed | Fast speed | Gap at 0–1 s | Gap at 1–2 s | Gap ≥ 0.15 |
|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | Start | 1.3286 | 1.3440 | 0.0073 | 0.0235 | 0 |
| Rapid short steps | A | 1.3402 | 1.3801 | 0.0179 | 0.0619 | 0 |
| Rapid short steps | B | 1.3510 | 1.3730 | 0.0132 | 0.0310 | 0 |
| Persistent toe support | Start | 1.2919 | 1.3480 | 0.0481 | 0.0642 | 0 |
| Persistent toe support | A | 1.3239 | 1.3733 | 0.0393 | 0.0596 | 0 |
| Persistent toe support | B | 1.2908 | 1.3596 | 0.0587 | 0.0789 | 0 |
| Excessive flight | Start | 1.2754 | 1.3520 | 0.0668 | 0.0864 | 0 |
| Excessive flight | A | 1.2487 | 1.3730 | 0.1068 | 0.1417 | 0 |
| Excessive flight | B | 1.2210 | 1.3820 | 0.1425 | 0.1795 | 19 |

Speeds are in m/s. Commands were 1.10 and 1.50 m/s for two seconds each. The within-block breakdown is diagnostic. Eligibility uses each entire block.

The review checked shared initialization, pre-update states and actions, optimizer step counts, test start states, command order and telemetry digests. No Phase 6 or 7 outcomes enter the screening decisions.

[Training protocol](Protocol.md) · [Per-trial results](Trials.csv) · [0.2-second windows](SpeedWindows.csv) · [Raw fit records](results.json) · [Comparison plan](../Phase67-AB/Protocol.md)
