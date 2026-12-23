# Walker2d · Phase 4E.18 development run

The queue schedules ten fits for 44 million new environment steps. Up to three fits run at a time. Each fit uses CPU PPO, 128 environments, four simulator workers, a minibatch size of 256 and ten epochs per update. Each full rollout collects 6,400 steps. The last rollout in each 2M block collects 3,200. The supervisor stops after the seven numerical comparisons. No case automatically advances to Phase 5.

| Question | Training seeds | New work | Comparison |
|---|---|---|---|
| Does increased touchdown separation correct rapid short steps? | 710001–710003 | 3 × 4M | Archived R0 and new R1-V2 |
| Does an independent walking policy benefit from a heel-lowering reward? | 720003 | 1 × 8M | Archived T0 and new T1 |
| Can the flight repair be repeated from one baseline with elevated unsupported time? | 810001–810003 | 6 × 4M | New F0 and F1 per seed |

## Common checks

Each endpoint uses 20 fixed starts. Retain all starts in the walk denominator. Both arms need at least 16 valid walks, the repair needs at least 16 strict walks, and at least 10 pairs must have identical initial states, valid gait on both sides and a speed difference of at most 0.20 m/s. Strict walking limits unsupported time to 10%. The original gait checks remain in force. Record technical failures separately. Earlier snapshots cannot rescue a missed endpoint.

Compare initial weights and first-rollout hashes for each pair. Rapid and flight hashes cover observations, actions, episode starts and value estimates. Toe hashes also cover the unchanged opening rewards. The archived R0 and T0 records are locked with SHA-256. Their steps are excluded from the live counter. The dashboard shows symptom counts among valid walks. Paired endpoint decisions use the matched subset.

## Rapid short steps

Start from the 8M model trained with seed 47401. Preserve the optimizer and normalization. Continue for 4M at learning rate 0.000075. R1-V2, stored as R2, keeps the earlier R1 terms and adds capped credit for alternating loaded footfalls with separation between 14 and 30 cm. Use starts 1710000–1710019 and compare against both the original source and its unedited continuation. Keep 710001 in the table even though its original control resolved the symptom.

For rapid and toe comparisons, require at least 30% affected among valid control walks and matched controls, at most 10% among matched repairs and no new hard landing among matched walks. Rapid also requires a cadence decrease of at least 0.5 steps/s and a touchdown separation gain of at least 5 cm.

## Persistent toe support

T1 starts from scratch with the same initialization and 2M restart procedure as T0, learning rate 0.0003. It loads its own snapshot. The extra term rewards lowering a loaded heel while progressing upright, with one bounded bonus per completed stance. The online estimator samples at 125 Hz. The original offline detector evaluates at 500 Hz. Keep the 2 cm threshold, require full coverage and report rapid steps and impacts. Use 1720000–1720019 for the endpoint and 1721000–1721019 for supplementary checks.

Seed 730001 was selected after observing toe support in another experiment. It showed toe support on 16 of 16 valid development walks and 17 of 17 valid endpoint walks. This exploratory replay is excluded from the planned training comparisons. See [the diagnostic record](Toe730001.json).

## Unsupported time

Use the 8M F0 model from 610002. The preflight replay on starts 1810000–1810019 gave 19 valid walks and 7.39% mean unsupported time. For each new seed, both F0 and F1 resume the same weights, optimizer and normalization for 4M steps at 0.000075. Use the original rewards. Compare both at 12M cumulative steps. Require a reduction in mean unsupported time of at least 5 percentage points and at least 50% relative to the matched F0 walks. Report separate comparisons with the source to identify drift. The count above 10% is secondary. Report toe posture separately.

## Interpretation

Rapid and flight measure repeatability conditional on a selected source. Toe tests one selected training seed. The evaluation starts measure variability within each fit. Further independent validation and anonymous review remain separate.

[Launch record](Startup.json) · [Prior results](../Phase4E17/Results.md)
