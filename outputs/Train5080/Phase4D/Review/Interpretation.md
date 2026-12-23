# How to interpret the walking screen

The [archive audit](Walking-Audit.md) covers 720 trials from 38 checkpoints. Each trial begins with a reset. The same trained policy can supply many trials. The revised screen requires every check to pass in the same trial. Of 696 trials that lasted eight seconds, 359 passed their original screens and zero met all revised conditions. This result alone cannot establish the accuracy of the new screen.

## Similar speeds can mask different movements

Each row describes 20 trials. The table averages post-warm-up speed, the number of sustained changes of leading foot during seven seconds, and each foot’s median landing position relative to the opposite foot. A negative sign means landing behind the other foot.

| Data | Model | Speed (m/s) | Lead changes | Right (cm) | Left (cm) | Passed all checks |
|---|---|---:|---:|---:|---:|---:|
| Archive | Phase 3 B101, 10M | 1.32 | 20.0 | 45.0 | 29.1 | 0/20 |
| Archive | Phase 4 pair 9, R1 | 1.30 | 0.0 | 52.6 | -36.1 | 0/20 |
| New | Impact pilot R0 | 1.26 | 35.3 | 15.9 | 15.3 | 18/20 |
| New | Impact pilot R1 | 1.26 | 0.0 | -1.3 | 75.0 | 0/20 |

**Phase 3.** B101 alternated consistently. Its relative left–right placement difference averaged 42.9% against an exploratory 25% ceiling. It also triggered the low-foot-motion flag. Low clearance can occur without ground contact. A review of this motion is needed before calling it dragging.

**Phase 4.** The pair 9 candidate kept its right foot ahead throughout all 20 measured intervals. The support foot can change without the feet exchanging positions. The older screen allowed this behavior.

**New impact pilot.** All 18 passing R0 trials showed short, fast steps. Their mean cadence was 5.17 steps/s with a mean trial-median separation of 15.7 cm. None exceeded the hard-landing threshold. The proposed change produced no passing R1 trials. A paired impact estimate is unavailable. The cadence observation is exploratory and cannot replace the planned cadence comparison.

## Independent checks and limitations

The [geometry check](Geometry-Check.json) compared the two foot centers and lower edges with native MuJoCo geometry over 80,080 recorded poses from these four sets. The maximum absolute difference was below 10⁻¹⁰ m. Agreement supports the coordinate calculation. Thresholds and the interpretation of natural gait still need human review.

A [separate calibration](Additional-Calibration.csv) tested four additional checkpoints from the same B101 fit at five shared fresh starts each. Nineteen of these 20 trials passed the Phase 3 screen. All 20 missed the stricter placement and near-floor checks. Neither these 20 trials nor any [new pilot](../Phase4D-Report.md) contribute to the historical 720.

Checks on natural movement, success at reducing one target behavior, and recurrence after another edit answer separate questions. This analysis measures the first and screens candidates for the second. Recurrence remains untested.
