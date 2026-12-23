# Phase 6 V2 · Walker2d speed adaptation

**Toe-V2 passed 17/20 trials. Rapid-V2 passed 3/20.** Both fits completed 10 million new transitions. Parallel training and independent trace verification took 21 min 13 s in total.

| Policy | Valid walks | Original fault / valid walks | Slow (m/s) | Fast (m/s) | Gap (m/s) | MAE (m/s) | Joint passes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rapid-Slow, prior | 20 | 0/20 | 1.319 | 1.439 | 0.120 | 0.110 | 0/20 |
| Rapid-V2 | 19 | 0/19 | 1.378 | 1.514 | 0.136 | 0.140 | 3/20 |
| Toe-Start, prior | 20 | 0/20 | 1.199 | 1.287 | 0.088 | 0.120 | 0/20 |
| Toe-V2 | 17 | 0/17 | 1.138 | 1.475 | 0.337 | 0.041 | 17/20 |

Speed means include valid walks only. The archived controls and V2 policies used matched starts, command orders and case-specific gains. The denominators for the means changed. See [all 40 paired trials](Trials.csv) for individual outcomes.

- **Rapid** had one early termination at 7.368 s. Fifteen trials missed the gap alone. One missed both the gap and MAE. Slow walking averaged 0.278 m/s above the 1.10 m/s command.
- **Toe** completed all 20 trials. Three missed the strict foot-drag limit of less than 120 ms, with durations of 120, 120 and 128 ms. All 17 valid walks passed both speed criteria.

The independent case rule counts only the assigned symptom. All 17 valid Toe walks triggered the secondary short-step detector. All 19 valid Rapid walks triggered the secondary excessive-flight detector. These observations did not affect the case decisions.

Each case used one training seed. The design tests a bundle of changes on development starts and cannot isolate individual reward effects. The [protocol](Protocol.md) specifies the criteria and evaluation gains. No Phase 7 run was launched.
