# Walker2d | Speed-command pilot and progression

**No case cleared both pilot checks. All 12 comparison slots were held. No reward-editor calls, Phase 6 fits or Phase 7 recurrence measurements took place.**

Three fixed cases, one policy seed per case. The endpoints below are new measurements. Walk and Keep count trial outcomes, while each model was trained just once.

| Case | Preserve | Respond | Downstream status |
|---|---|---|---|
| Rapid short steps (710002) | Pass | Fail | Held |
| Persistent toe support (840001) | Fail | Fail | Held |
| Excessive unsupported time (830002) | Fail | Fail | Held |

40,000,000 pilot steps across six fits, 6,260 PPO iterations and 120 final trials. UTC interval 2026-12-17T07:09:38+00:00 to 2026-12-17T07:44:40+00:00.

## Endpoint checks

| Case | Test | Walk | Early end | Keep | Target / valid | MAE | Fast − slow | Track | Joint |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rapid | Preserve | 20 | 0 | 20 | 0/20 | 0.123 | 0.016 | 0 | 0 |
| Rapid | Respond | 20 | 0 | 20 | 0/20 | 0.107 | 0.060 | 0 | 0 |
| Toe | Preserve | 14 | 6 | 14 | 0/14 | 0.132 | -0.007 | 0 | 0 |
| Toe | Respond | 0 | 20 | 0 | n/a | n/a | n/a | 0 | 0 |
| Flight | Preserve | 15 | 0 | 8 | 7/15 | 0.148 | 0.006 | 0 | 0 |
| Flight | Respond | 0 | 20 | 0 | n/a | n/a | n/a | 0 | 0 |

Walk, Keep, Track and Joint each use all 20 starts. Keep counts valid walks without the target symptom. MAE and fast minus slow are means in m/s over valid walks only. Track counts valid walks meeting both speed checks. Joint counts trials passing walking, retention and speed together. A dash or n/a means there were no valid walks to measure.

## Speed task on Respond

| Case | Walk | MAE ≤ 0.15 | Response ≥ 0.15 | Both |
|---|---:|---:|---:|---:|
| Rapid | 20 | 20 | 0 | 0 |
| Toe | 0 | 0 | 0 | 0 |
| Flight | 0 | 0 | 0 | 0 |

## What blocked progression

* **Rapid.** All 20 Respond walks met the error test, but none separated the fast and slow blocks by 0.15 m/s. The largest separation was 0.066 m/s. No original rapid-step event was detected in either fit.
* **Toe.** Six Preserve episodes ended at the lower height limit. The remaining 14 walks showed no persistent toe support.
* **Flight.** All 20 Preserve episodes reached eight seconds. Five failed the step-regularity test. Seven of the 15 valid walks had unsupported time above 10%.
* **Toe and Flight under Respond.** All 40 endpoints exceeded the torso angle limit at action six (0.048 seconds), before the first speed change at 2 seconds. No old symptom rate is estimable. Mean training episode length was already about six steps by 2M steps in both fits and remained there at every later 2M checkpoint.

Replaying all 46 early endings in stock Walker2d with saved actions reproduced every termination step. The largest absolute position discrepancy was below 0.000001. [Termination audit](Termination-audit.json)

The pilot used the maximum allowed speed cost (4), applied from the first action while filtered speed starts at zero. This could discourage long episodes during early learning. The pilot tested one coefficient and cannot isolate a cause. The original reward also still favors 1.30 m/s. No extra training was launched.

## Interpretation

Preserve retained the repaired reward and exposed the speed cue. Its gate requires at least 16 valid walks with at most 10% showing the original target and no missing target measurements among valid walks. Respond added one prespecified speed-error penalty. It requires at least 16 joint successes. The two tests used disjoint initial-state panels. Other symptoms were descriptive only.

All three historical pairs first passed a separate recheck. The independent AI reviewer inspected anonymous pose strips and load traces and identified the one early fall already counted in the Rapid archive recheck. There was no human review.

These results concern the selected policies and one calibration cost. They do not decide whether a language model benefits from seeing the repair history.

[Pilot protocol](../Phase5-Fixed/Protocol.md) · [All 120 outcomes](Trials.csv) · [Review record](Review/resolution.json) · [Downstream protocol](Protocol.md)
