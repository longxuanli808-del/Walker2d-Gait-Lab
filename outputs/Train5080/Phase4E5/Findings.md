# Walker2d | Does early stopping explain the baseline failures?

**Phase 4E.5 · Neither PPO setting passed the baseline screen on both seeds.** Disabling KL stopping produced a walking baseline with rapid short steps on 47401. It failed to reproduce that behavior on 48401. A reward repair comparison still needs a reproducible baseline.

| Training seed | Optimizer stop | Walks in 20 primary trials | Target among walks | Early endings | Walks on 20 new shared starts | Target among those walks |
|---|---|---:|---:|---:|---:|---:|
| 47401 | A · off | 20 | 20/20 | 0 | 20 | 20/20 |
| 47401 | B · on | 2 | 0/2 | 18 | 2 | 0/2 |
| 48401 | A · off | 2 | 0/2 | 18 | 6 | 0/6 |
| 48401 | B · on | 0 | — | 20 | 0 | — |

A dash indicates an undefined conditional rate. Only a walking trial can exhibit the target for this study. Data from the extra starts are secondary. The second set of starts tests the same fitted policies and provides no additional training replicates.

## What ended early?

All four fits completed 2 million environment steps each. Under B, PPO could skip remaining optimizer steps for a rollout when its KL estimate exceeded 0.0225. The two B fits used 47,129 and 50,284 optimizer steps respectively. Each A fit used 78,130. Each seed had identical initial weights and identical rollout data through its first shortened update. B reproduced the archived 4E.4 R0 evaluation arrays exactly for both seeds.

An evaluation trial could last up to 8 seconds. Of the 80 primary trials, 56 terminated early. In every one, the last torso height was below 0.8 m and the maximum horizontal separation between foot centers stayed below 1.9 cm. Even in a fixed 800 ms window the median peak separation for early endings ranged from 0.20 to 0.54 cm across the three affected fits. These observations describe the failures without assigning a cause.

## Interpretation

A on 47401 averaged 5.31 verified steps per second and a 17.4 cm median forward lead averaged across trials. The improvement in walking over B was 18 additional passes on 47401 and two on 48401. No benefit in generalization can be inferred from two reused training seeds. The task thresholds are exploratory. No R1 policy, independent approval or recurrence test was part of this study.

A useful next diagnostic would freeze the weights and observation statistics and compare deterministic and sampled actions at reset using paired initial states and repeated action seeds. This could help explain why training episodes were often long while the final deterministic policy had trouble separating its feet. Such a diagnostic would leave all primary outcomes intact.

[Interactive trials](Trial-view.html) · [Primary report](Phase4E5-Report.md) · [Common starts](Checkpoint-diagnostic/Report.md) · [Early motion](Start-analysis.md) · [Motion audit](MotionAudit/Audit.md) · [Pilot clips](Review/47401/review.html) · [Replication clips](Review/48401/review.html) · [Reproduction archive](Phase4E5-Records.zip)
