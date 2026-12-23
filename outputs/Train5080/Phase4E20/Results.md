# Walker2d · Phase 4E.20 development results

**2/3 toe controls qualified. The ramped flight penalty passed on 3/3 training seeds. The fixed penalty passed on 1/3 using the same revised gait checks.**

The six new CPU PPO fits completed 48,000,000 environment steps in 0:35:04. Each fit used 128 environments and 1,252 PPO iterations. The supervisor recorded a minimum of 15.9 GiB of available system memory. Execution ended after the development screens. No new rapid-step fit, toe repair or formal validation was run.

## Rapid short steps and historical review

The revised gait check tests foot clearance and alternating support without imposing a minimum step length beyond a small numerical tolerance. It recovered 77 of 5,420 archived walks. Only one of 24 historical paired decisions changed. Flight seed 830002 now passes with the fixed penalty despite rapid short steps. The [historical audit](Historical-review.md) preserves both scores.

Rapid V3 retained its two successful pairs. For both 710002 and 710003, 20 of 20 matched reference walks showed rapid short steps and none did after repair. On 710001 the control had no rapid short steps on the 19 matched starts, so there was no fault to repair. These runs shared a source policy.

## Toe controls

The entries count trials with persistent toe support among valid walks, from 20 attempted starts per checkpoint. The 8M column determines eligibility. A seed must pass the walking check at least 16 times, have complete heel measurements and show persistent toe support on at least 30% of valid walks.

| Training seed | 2M | 4M | 6M | 8M | Valid walks at 8M | Screen |
|---|---:|---:|---:|---:|---:|---|
| 840001 | 18/18 | 19/19 | 20/20 | 20/20 | 20/20 | eligible |
| 841001 | 1/1 | — | — | — | 0/20 | gait failed |
| 842001 | — | — | 17/17 | 20/20 | 20/20 | eligible |

Each panel uses the same development starts. The 20 starts measure variation within one trained policy. They cannot be counted as independent training seeds. A qualifying control demonstrates the fault only. Its repair remains untested in this run.

**Why 841001 failed.** All 20 episodes lasted eight seconds. For both feet in each episode, fewer than 75% of the measured landings placed the moving foot ahead of the other foot. This fails the forward placement component of the combined symmetry check. Only three trials exceeded the 25% step-length asymmetry limit, and 11 failed the timing check. The failures overlap. Airborne time had no role in this decision. Toe prevalence is unknown for this seed because there were no eligible walks.

## Unsupported time

The reference F0 and fixed F1 (A) come from 4E.19. In B, only the additional unsupported-foot penalty rises linearly over the first 2M transitions. It remains at full strength for the final 6M. Each pair uses the same initial weights, reset block, training budget and evaluation starts. We verified the first pre-update rollout against A. The two treatments can produce different sets of valid walks.

| Seed | F1 schedule | F0 walks | F1 walks | Matched | F0 unsupported | F1 unsupported | Drop in points | Relative drop | Screen |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 830001 | fixed | 20/20 | 0/20 | 0 | — | — | — | — | gait failed |
| 830001 | ramp | 20/20 | 19/20 | 19 | 13.89% | 4.41% | 9.48 | 68.26% | passed |
| 830002 | fixed | 20/20 | 18/20 | 18 | 18.30% | 0.76% | 17.54 | 95.84% | passed |
| 830002 | ramp | 20/20 | 20/20 | 20 | 18.35% | 0.31% | 18.04 | 98.33% | passed |
| 830003 | fixed | 16/20 | 0/20 | 0 | — | — | — | — | gait failed |
| 830003 | ramp | 16/20 | 17/20 | 14 | 12.64% | 1.06% | 11.58 | 91.64% | passed |

Flight eligibility includes a 20% unsupported-time ceiling. [Gait checks](Gait-checks.csv) separate basic walks from flight eligibility. The screen requires at least 16 eligible walks per arm, 16 repaired walks with at most 10% unsupported time and 10 same-start pairs within 0.20 m/s. Mean unsupported time on those pairs must drop by at least 5 percentage points and 50% relative to F0. A dash indicates no estimate. Early terminations stay in the walking denominator.

### Direct comparison on common starts

The table uses only starts passing the walking and speed criteria across all three arms. A missing comparison means walking performance can still be compared, but the direct change in unsupported time cannot be estimated.

| Seed | Starts in common | F0 reference | A fixed | B ramp |
|---|---:|---:|---:|---:|
| 830001 | 0 | — | — | — |
| 830002 | 18 | 18.30% | 0.76% | 0.33% |
| 830003 | 0 | — | — | — |

### Other outcomes

The following counts apply to the matched F0 and B walks for each seed. These behaviors are recorded separately from the flight decision.

| Seed | Pairs | Rapid before → after | Toe before → after | Hard landing before → after |
|---|---:|---:|---:|---:|
| 830001 | 19 | 0 → 0 | 19 → 19 | 0 → 0 |
| 830002 | 20 | 0 → 0 | 0 → 0 | 0 → 0 |
| 830003 | 14 | 0 → 0 | 14 → 0 | 0 → 0 |

### Preview versus evaluation

The monitor uses one separate starting state per task. Its first episode is shown below for each 8M model. These previews are excluded from the scored panels. An early ending here can coexist with a high pass count on the 20 evaluation starts.

| Fit | Preview start | First episode | Preview gait | Evaluation walks |
|---|---:|---:|---|---:|
| 830001-F1 | 406000 | 1.48 s | ended early | 19/20 |
| 840001-T0 | 407500 | 8.00 s | passed | 20/20 |
| 830002-F1 | 406000 | 8.00 s | passed | 20/20 |
| 830003-F1 | 406000 | 8.00 s | passed | 17/20 |
| 841001-T0 | 407500 | 8.00 s | failed | 0/20 |
| 842001-T0 | 407500 | 8.00 s | passed | 20/20 |

## Interpretation and provenance

These are development data. The gait change followed inspection of 830002. The original 4E.19 decisions are preserved. The flight development seeds were intentionally reused to compare schedules, and both schedules have now been examined. No fresh confirmation seeds were consumed. The rapid-step reward and checkpoints were left unchanged.

Recomputing the gait and target labels from 300 recorded trajectories across 15 new panels reproduced the saved results. The [replay checks](Replay-checks.json) include all three toe seeds at four checkpoints and all three flight seeds at 8M. File checks covered 30 new checkpoints and six archived Rapid V3 checkpoints, including normalization data.

[Protocol](Protocol.md) · [Historical audit](Historical-review.md) · [Training checks](Training-checks.csv) · [Toe checkpoints](Toe-screen.csv) · [Flight comparisons](Flight-screen.csv) · [Trial data](Development-trials.csv) · [Paired decisions](Queue.json)
