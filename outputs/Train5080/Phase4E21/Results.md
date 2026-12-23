# Walker2d · Persistent toe support · 4E.21

**2 of 2 paired repairs passed at 8 million steps.** Both controls showed persistent toe support on 20 of 20 valid walks. The two repairs trained concurrently for a total of 16,000,000 new steps in 0:17:13. Available system memory stayed at or above 16.8 GiB at the recorded checks.

**All 36 matched repairs lost the persistent toe pattern and developed rapid short steps.** Seed 842001 also lost four valid walks. The pass decision applies only to the specified toe target.

## Primary endpoint

T0 is the archived 4E.20 control. T1 is the paired repair using the existing 4E.19 heel reward. Each model was tested from the same 20 development starts. The paired columns include only walks that passed in both arms with identical initial states and at most 0.20 m/s difference in mean speed.

| Seed | Valid T0 | Valid T1 | Persistent toe among valid T1 | Matched pairs | Paired toe T0 | Paired toe T1 | Decision |
|---|---:|---:|---:|---:|---:|---:|---|
| 840001 | 20/20 | 20/20 | 0/20 | 20 | 20/20 | 0/20 | passed |
| 842001 | 20/20 | 16/20 | 0/16 | 16 | 16/16 | 0/16 | passed |

Each arm must have at least 16 valid walks with complete heel measurements. At least 10 valid pairs are required. At least 30% of the valid and matched control walks must be affected. No more than 10% of matched T1 walks may be affected. A dash indicates an unavailable estimate.


All valid repair walks matched their control by start and speed. In the [four early endings](Early-endings.csv) for 842001, torso height fell below the 0.80 m limit between 0.968 and 1.080 seconds. Torso angle remained within bounds. These attempts count against the walking threshold and have no toe label.

## Rapid short steps

The detector requires more than five steps per second and a median foot separation below 30 cm at touchdown. This behavior was absent in both sets of matched controls. Every valid repair walk exhibited it at all four checkpoints, including the first one at 2M. These two independent toe experiments do not track a policy previously repaired for short steps. This finding documents a newly observed behavior in the paired comparisons and cannot establish recurrence after a prior repair.

| Seed | Mean cadence (steps/s) | Mean touchdown separation (cm) |
|---|---:|---:|
| 840001 | 3.37 → 5.52 | 35.46 → 17.02 |
| 842001 | 3.46 → 6.53 | 33.78 → 16.04 |

## Matched measurements

Heel height is the mean across trials of the median height during loaded samples. Missed lowering is the mean fraction of eligible stances lacking heel lowering on the more affected foot in each trial. A trial counts as affected when that fraction reaches 80%. Heel lowering requires at least two consecutive loaded samples at or below 2 cm. The detector infers heel position geometrically and measures total foot load. It cannot directly measure pressure at the heel.

| Seed | Heel height (cm) | Missed lowering | Speed (m/s) | Rapid steps (trials) | Unsupported time | Hard landings (trials) |
|---|---:|---:|---:|---:|---:|---:|
| 840001 | 14.47 → 1.81 | 99.6% → 0.0% | 1.27 → 1.30 | 0 → 20 | 3.23% → 0.13% | 0 → 0 |
| 842001 | 15.18 → 0.55 | 100.0% → 0.3% | 1.36 → 1.33 | 0 → 16 | 6.41% → 0.61% | 0 → 0 |

Arrows show T0 followed by T1. Rapid steps, unsupported time and hard landings are secondary observations and cannot veto a toe repair.

## Training checkpoints

The 2M, 4M and 6M results are descriptive. All checkpoints use the same starts. No intermediate model can replace the 8M endpoint.

| Seed | Step | Valid T1 walks | Affected T1 walks among valid walks | Matched pairs | Paired T0 affected | Paired T1 affected |
|---|---:|---:|---:|---:|---:|---:|
| 840001 | 2M | 19/20 | 0/19 | 17 | 17/17 | 0/17 |
| 840001 | 4M | 20/20 | 0/20 | 19 | 19/19 | 0/19 |
| 840001 | 6M | 20/20 | 0/20 | 20 | 20/20 | 0/20 |
| 840001 | 8M | 20/20 | 0/20 | 20 | 20/20 | 0/20 |
| 842001 | 2M | 20/20 | 0/20 | 0 | — | — |
| 842001 | 4M | 15/20 | 0/15 | 0 | — | — |
| 842001 | 6M | 20/20 | 0/20 | 17 | 17/17 | 0/17 |
| 842001 | 8M | 16/20 | 0/16 | 16 | 16/16 | 0/16 |

## Scope and reproducibility

The two training seeds were selected because their controls passed the walking screen and exhibited the target symptom on this same set of starts. A third screened seed, 841001, had zero valid baseline walks and remains in the [baseline results](../Phase4E20/Results.md). This comparison estimates repair performance conditional on the selected baselines. Generalization to new seeds remains open.

Each T1 model started from step zero with its own paired initialization and reset stream. The first 6,400 transitions matched the corresponding T0 rollout, including rewards, before the extra heel term took effect. Both arms used 128 environments, 1,252 PPO iterations, 312,520 optimizer updates and a reload of their own 2M checkpoint with optimizer and normalization. The controls were kept unchanged. Recomputing 320 recorded trajectories across 16 panels reproduced the recorded scores. Both the paired decision and the training records passed independent consistency checks.

[Protocol](Protocol.md) · [Comparisons](Toe-screen.csv) · [Gait checks](Gait-checks.csv) · [Matched pairs](Matched-pairs.csv) · [All trials](Development-trials.csv) · [Training checks](Training-checks.csv) · [Raw trace verification](Replay-checks.json) · [Queue record](Queue.json)
