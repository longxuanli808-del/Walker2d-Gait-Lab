# Walker2d · Phase 4E.22 results

**No direction met the prespecified three-of-three requirement.** Persistent toe support and excessive flight each had one successful comparison. In the rapid-step experiment, all three controls lost the target behavior during continued training.

The run completed 17 training jobs in 1 h 24 min 29 s, with 112 million new transitions and 17,528 PPO iterations. One conditional repair was skipped. The Windows review rescored 360 stored trajectories, including 20 from the shared source. An independent Mac check reproduced all nine decisions.

## Outcomes by training seed

Walk counts are out of 20 starts per arm. Target counts describe affected walks among speed-matched pairs. Flight reports mean time without foot support. A dash means that no comparison was possible.

| Target | Seed | Valid walks, control → repair | Matched pairs | Target, control → repair | Interpretation |
|---|---:|---:|---:|---:|---|
| Rapid | 910101 | 18 → 20 | 18 | 0/18 → 0/18 | No rapid short steps in the continued control. |
| Rapid | 911101 | 19 → 20 | 19 | 0/19 → 0/19 | No rapid short steps in the continued control. |
| Rapid | 912101 | 20 → 20 | 20 | 0/20 → 0/20 | No rapid short steps in the continued control. Cadence fell by only 0.45 steps/s. |
| Toe | 920101 | 20 → skipped | — | — | All 20 control walks were valid. None showed persistent toe support, so the repair was skipped. |
| Toe | 921101 | 20 → 20 | 20 | 20/20 → 0/20 | Passed. All 20 repaired walks also showed rapid short steps. |
| Toe | 922101 | 18 → 0 | — | — | Four repair trials ended early. The other 16 failed the symmetry check. |
| Flight | 930101 | 14 → 20 | 14 | 0.41% → 1.02% | Six control trials ended early. The required minimum was 16 valid walks. |
| Flight | 931101 | 20 → 19 | 19 | 4.53% → 13.11% | The control mean was below 5%. Unsupported time increased under repair. |
| Flight | 932101 | 20 → 20 | 20 | 8.85% → 2.14% | Passed. All 20 matched pairs showed persistent toe support in both arms. |

## How to interpret the rapid-step result

The shared 8M-step source showed rapid short steps on 20 of 20 starts. All three V3 repairs passed the comparison with that source. Each control received the same 4M additional steps with the original reward. The controls also recorded zero affected walks. This prevents attribution of symptom removal to the reward change alone.

The continuous measures still show differences. These are descriptive and do not change the locked decisions.

| Seed | Cadence in steps/s, control → repair | Forward placement in cm, control → repair |
|---:|---:|---:|
| 910101 | 4.88 → 3.75 | 17.7 → 25.2 |
| 911101 | 4.93 → 3.90 | 17.7 → 24.1 |
| 912101 | 4.46 → 4.01 | 19.6 → 25.1 |

Secondary behaviors were recorded separately. The new rapid steps in toe repair 921101 warrant follow-up. Establishing recurrence would require observing onset, resolution and return in the same experimental sequence. These results cover numerical checks only.

[Locked protocol](Protocol.md) · [Numerical review](Review.md) · [Paired results](Comparisons.csv) · [Source comparisons](Rapid-source.csv) · [Gait checks](Gait-checks.csv) · [All evaluation trials](Validation-trials.csv)
