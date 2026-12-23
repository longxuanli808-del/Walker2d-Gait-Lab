# Rapid-V2 · Why the speed check failed

Three of 20 trials passed all criteria. One ended at 7.368 seconds. Among the 19 valid walks, 15 missed only the speed gap and one missed both the gap and mean absolute error. No valid walk triggered the original short-step detector. The excessive-flight flag is a secondary observation and does not affect the Rapid decision.

## Matched comparison

The same 19 initial states produced valid walks for all three policies. The original 20-trial decisions are unchanged. The slow and fast commands lasted two seconds each, with targets of 1.10 and 1.50 m/s. Input gain was 1.25 for all policies.

| Policy | Slow, first second | Slow, second second | Slow average | Fast average | Gap | MAE |
|---|---:|---:|---:|---:|---:|---:|
| Phase 5 staged 10M | 1.311 | 1.247 | 1.279 | 1.441 | 0.162 | 0.092 |
| Rapid-Slow | 1.354 | 1.286 | 1.320 | 1.440 | 0.120 | 0.110 |
| Rapid-V2 | 1.393 | 1.363 | 1.378 | 1.514 | 0.136 | 0.140 |

All speeds are in m/s. Both blocks became faster on every paired start relative to Rapid-Slow. V2 gained 0.074 m/s in the fast block and 0.058 m/s in the slow block. Slow speed stayed above 1.34 m/s during the second second on all 19 valid walks. Even the three passing trials averaged at least 1.35 m/s during the slow cue.

## Diagnostic interpretation

The slow-block alternating step rate decreased from 3.52 to 3.25 Hz, while mean trial-median foot separation at landing increased from 26.7 to 29.2 cm. The archived trajectory hashes were verified before analysis. The speed gap was reproduced using 0.2 s root displacements. Per-cue step estimates use alternating transferred landings within the cue, with the archived stride detector's clearance and load filters. Foot separation is a proxy for gait strategy and differs from distance traveled per step.

The threefold slow overspeed penalty is already active in late training. Applying its rule to each complete rolling 0.2 s window in the 19 valid V2 slow segments found overspeed throughout. This describes evaluation trajectories, not training-time penalty frequency. Progress saturates at target speed, so overspeed leaves the associated foot-placement bonus fully available. Other reward terms still penalize overspeed. The bundled design does not isolate the cause.

[Per-cue data and 0.2 s windows](Speed-by-cue.csv) · [All decisions](../Trials.csv)
