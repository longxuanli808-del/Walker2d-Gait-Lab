# Walker2d · Directional speed training and a frozen input check

- **Rapid** · Held at Phase 5
- **Toe** · Held at Phase 5

One 2M-step continuation and three frozen evaluations took 0:04:16. Every policy was scored on 20 fresh starts. All speeds are in m/s.

| Case | Arm | Walk | Repair kept | Slow | Fast | MAE | Fast − slow | Joint |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Rapid | Control | 20 | 20 | 1.3059 | 1.3722 | 0.1113 | 0.0662 | **0** |
| Rapid | Variant | 20 | 20 | 1.2822 | 1.3629 | 0.1022 | 0.0807 | **0** |
| Toe | Control | 20 | 20 | 1.2844 | 1.3623 | 0.1074 | 0.0779 | **0** |
| Toe | Variant | 20 | 20 | 1.2400 | 1.3938 | 0.0867 | 0.1538 | **14** |

The threshold is 16 joint successes. In each trial the walker must walk validly, retain its own repair, keep mean absolute speed error at or below 0.15 and produce a fast minus slow gap of at least 0.15. Speeds are averaged over valid walks. All decisions use unrounded individual values.

## Variant checks

- **Rapid** · 0 invalid walks. Of 20 valid walks, 0 did not demonstrate repair retention, 0 missed the error limit and 20 missed the speed gap.
- **Toe** · 0 invalid walks. Of 20 valid walks, 0 did not demonstrate repair retention, 0 missed the error limit and 6 missed the speed gap.

Failure counts may overlap. A trial with invalid gait cannot establish repair retention.

## Paired changes

- **Rapid** · On 20 shared valid starts the mean change in speed gap was 0.0144 m/s. The gap increased on 17 starts.
- **Toe** · On 20 shared valid starts the mean change in speed gap was 0.0758 m/s. The gap increased on 20 starts.

Rapid uses training seed 710002 and a matched 2M-step archived control. The new policy was trained from the same Rapid-A endpoint, adding a coefficient of 2 for slow overspeed and fast underspeed. This checks a combined change. Both the original optimizer state and first neutral rollout matched.

Toe uses training seed 840001. Both arms replayed the same frozen Toe-Control checkpoint. Only the gain on the normalized command deviation changed, from 1 to 2. The first 250 actions matched on all starts. The 18/20 result from earlier exploratory replays was excluded. The new panel tests additional initial states with this fixed model.

All 20 Toe trials improved both their speed gap and mean absolute error relative to unit gain. The six gaps below the threshold were 0.143514, 0.143531, 0.145283, 0.145773, 0.146928, 0.149969 m/s. The group mean exceeded 0.15 but only 14 individual trials crossed the threshold.

## Speed response timing

| Case | Arm | Gap at 0–1 s | Gap at 1–2 s | Full gap ≥ 0.15 |
|---|---|---:|---:|---:|
| Rapid | Control | 0.0365 | 0.0960 | 0 |
| Rapid | Variant | 0.0360 | 0.1254 | 0 |
| Toe | Control | 0.0621 | 0.0938 | 0 |
| Toe | Variant | 0.1162 | 0.1913 | 14 |

The timing split is descriptive. Only the full two-second command intervals enter the decision. Each case uses a single fixed training seed. These tests establish no estimate of recurrence under later reward edits.

[Protocol](Protocol.md) · [Trials](Trials.csv) · [Speed windows](SpeedWindows.csv) · [Run records](results.json) · [Next-stage protocol](../Phase67-Pair/Protocol.md)
