# Walker2d · Testing slow-command penalties and command sensitivity

Four continuations across two matched pairs added 8 million steps in 0:10:33, including endpoint checks. Each direction uses a single selected training seed. The 20 evaluation starts are repeated trials per policy.

- **Rapid short steps** · Held. Neither arm reached 16 joint successes.
- **Persistent toe support** · Held. Neither arm reached 16 joint successes.

## Endpoint results

Start shows the frozen 4M adaptation checkpoint on the same 20 test starts. Control and Variant each resumed it for 2M steps. Rapid resumed Rapid-A and Toe resumed Toe-B. Only the two continuations determine eligibility.

Rapid changes the penalty for exceeding the slow command. Toe changes the gain on the speed input. Gait and target-specific repair checks stay fixed.

| Case | Policy | Walk /20 | Repair kept /20 | Speed MAE (m/s) | Fast − slow (m/s) | Joint /20 |
|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | Start | 20 | 20 | 0.1257 | 0.0403 | 0 |
| Rapid short steps | Control | 20 | 20 | 0.1128 | 0.0614 | 0 |
| Rapid short steps | Variant | 19 | 19 | 0.1165 | 0.0458 | 0 |
| Persistent toe support | Start | 20 | 20 | 0.1110 | 0.0684 | 0 |
| Persistent toe support | Control | 20 | 20 | 0.1080 | 0.0771 | 0 |
| Persistent toe support | Variant | 20 | 20 | 0.0860 | 0.1434 | 1 |

Joint success requires valid gait, no original target event, speed MAE ≤ 0.15 m/s and fast minus slow ≥ 0.15 m/s on the same trial. The threshold is 16 successes out of 20. Speed means use valid walks only. Invalid walks provide no evidence of repair retention.

## Within-start differences

| Case | Comparison | Valid pairs | Change in speed response (m/s) |
|---|---|---:|---:|
| Rapid short steps | Control − Start | 20 | 0.0212 |
| Rapid short steps | Variant − Control | 19 | -0.0165 |
| Persistent toe support | Control − Start | 20 | 0.0087 |
| Persistent toe support | Variant − Control | 20 | 0.0662 |

The two policies must both walk validly on a given start to enter a paired mean. Control minus Start estimates the change after further training under the prior settings. Variant minus Control compares settings at an equal budget. Differences apply only to the selected cases.

## Timing of the response

| Case | Policy | Slow speed | Fast speed | Gap at 0–1 s | Gap at 1–2 s | Gap ≥ 0.15 |
|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | Start | 1.3391 | 1.3794 | 0.0215 | 0.0591 | 0 |
| Rapid short steps | Control | 1.3091 | 1.3705 | 0.0234 | 0.0995 | 0 |
| Rapid short steps | Variant | 1.3107 | 1.3565 | 0.0205 | 0.0710 | 0 |
| Persistent toe support | Start | 1.2904 | 1.3588 | 0.0568 | 0.0801 | 0 |
| Persistent toe support | Control | 1.2843 | 1.3614 | 0.0608 | 0.0934 | 0 |
| Persistent toe support | Variant | 1.2326 | 1.3759 | 0.1165 | 0.1702 | 1 |

Speeds are in m/s. Commands were 1.10 and 1.50 m/s for two seconds each. The within-block breakdown is diagnostic. Eligibility uses each entire block.

The review checked shared initialization, pre-update states and actions, optimizer step counts, test start states, command order and telemetry digests. No Phase 6 or 7 outcomes enter the screening decisions.

[Training protocol](Protocol.md) · [Per-trial results](Trials.csv) · [0.2-second windows](SpeedWindows.csv) · [Raw fit records](results.json) · [Comparison plan](../Phase67-Focus/Protocol.md)
