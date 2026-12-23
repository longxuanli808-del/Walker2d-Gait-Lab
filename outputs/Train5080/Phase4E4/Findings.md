# Walker2d | Can the rapid short-step pattern be repaired?

**Phase 4E.4 · No qualified repair.** Neither training seed produced a matched trial where both models walked. The effect of the reward change on rapid short steps remains unknown. Both 10M confirmations were skipped. Recurrence testing has not started.

## Primary results

Each row represents two independently trained CPU policies at 2M environment steps each. Each pair shared its starting weights and 20 evaluation starts. The two pairs used different starts. The minimum is 16 walking passes per arm and 10 matched trials per pair. A match requires a walking pass by both policies on the same start, with speeds within 0.20 m/s.

| Training seed | R0 completed 8 s | R0 walked | R1 completed 8 s | R1 walked | Matched |
|---|---:|---:|---:|---:|---:|
| 47401 | 2/20 | 2/20 | 0/20 | 0/20 | 0/20 |
| 48401 | 0/20 | 0/20 | 17/20 | 15/20 | 0/20 |

- **Baseline reproducibility.** R0 showed the target pattern in neither of the two qualifying walks on seed 47401. Seed 48401 produced no qualifying baseline walks. The target requires both a cadence above 5 Hz and median forward foot placement below 0.30 m.
- **Repair behavior.** On seed 48401, three R1 trials ended early and two completed trials failed symmetry. One of the 15 qualifying walks met the rapid short-step definition. Across the 17 complete R1 trials, unsupported time averaged 0.12% and stayed within the 10% limit in every trial. Seed 47401 had no complete R1 trials. There is no matched estimate of a reduction.
- **Early termination.** All 61 early terminations in the 80 primary trials crossed the 0.8 m lower bound on torso height. None crossed the angle limit. The duration medians were 1.064 s and 1.564 s for R0 and R1 on 47401, and 1.088 s and 8.000 s on 48401. This identifies the termination condition. Its cause requires a separate test.

## Common-start check

With the same 20 additional initial states for all four frozen policies, R0 and R1 passed walking 5 and 0 times on 47401, and 0 and 16 times on 48401. The different outcomes persisted when initial states were held fixed. This secondary check yielded no matches and cannot replace a primary endpoint. The 20 starts are repeated measures on each policy.

## Interpretation and next test

R0 retained its previous reward. Both arms used PPO with a KL stopping criterion inside each rollout. R1 added a penalty when neither foot bore at least 5% of body weight. All four models reached their scheduled budgets. The KL rule shortened 116–181 of the 313 updates per model. The training seeds also changed from the previous round, so its results cannot isolate the effect of either change.

Before another repair attempt, test whether the baseline can both walk and reproduce the target. A useful diagnostic would hold R0, training seeds, initial weights, step budgets and evaluation starts fixed while varying only the PPO stopping rule. A new confirmation would require independent seeds. No further training was launched.

[Study protocol](Protocol.json) · [Primary report](Phase4E4-Report.md) · [Trial scores](Phase4E4-Episodes.csv) · [Termination analysis](Termination.md) · [Support analysis](MotionAudit/Support.md) · [Motion checks](MotionAudit/Audit.md) · [Common starts](Checkpoint-diagnostic/Report.md) · [Pilot replay](Review/47401/review.html) · [Replication replay](Review/48401/review.html) · [Reproducible primary archive](Phase4E4-Records.zip)
