# Rapid short steps in Walker2d

**Phase 4E.3 · No qualified repair.** The revised baseline produced the intended gait fault in one fit. A second fit did not reproduce it on the same test starts. Neither scheduled pair provided a valid comparison of repair effects.

## Scheduled endpoints

| Seed and steps per arm | Baseline R0 | Proposed repair R1 | Jointly eligible starts |
|---|---|---|---:|
| 37401 · 2M pilot | 16/20 passed walking. All 16 exhibited rapid short steps. Four ended early. | 20/20 completed. All 20 exceeded the unsupported-time limit and failed the walking screen. | 0/20 |
| 38401 · 4M diagnostic | All 20 ended early. | 20/20 completed. None passed walking. Failures included unsupported time, low clearance, drag and placement checks. | 0/20 |

The 16 qualifying pilot R0 trials averaged 5.88 steps/s and 15.98 cm forward lead at landing. The weaker foot carried 49.21% of the load on average. R1 averaged 11.73% unsupported time across its 20 complete trials, exceeding the 10% limit. The mean was still 11.31% when counting only samples with zero normal load on both feet. A failed walk has no target label. The paired repair effect is unassessable.

## Separate diagnostic on the same starts

Both 2M baseline checkpoints were evaluated on 20 new, identical starts. Seed 37401 passed walking 18 times and exhibited the fault in all 18. Seed 38401 passed 13 times and exhibited the fault in none of those trials. At 4M, seed 38401 passed once on those starts. The diagnostic uses repeated observations of two fitted models. It is excluded from the scheduled decisions.

## Method and limits

Only the baseline credit for an accepted alternating step changed. It increases with forward lead from 10 cm up to 18 cm, then levels off. Both arms used the same bilateral policy architecture and matched initialization within each pair. The proposed repair reward, physics and walking checks were unchanged. These are exploratory, task-specific thresholds.

The failed pilot blocked both 10M confirmations. Other fault cases and recurrence tests were outside this run. The review packets contain anonymous motion clips. Independent human ratings are pending.

[Protocol](Protocol.json) · [Endpoint report](Phase4E3-Report.md) · [Common-start diagnostic](Checkpoint-diagnostic/Report.md) · [Support sensitivity](MotionAudit/Support.md) · [Reward replay](Reward-replay.md) · [Pilot clips](Review/37401/review.html) · [Diagnostic clips](Review/38401/review.html) · [Archive](Phase4E3-Records.zip)
