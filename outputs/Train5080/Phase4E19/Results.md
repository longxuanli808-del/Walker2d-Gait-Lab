# Walker2d · Phase 4E.19 results

**Two rapid-step comparisons and one toe comparison passed the prespecified screens.** The three flight repairs produced no qualifying pairs. A separate check on seed 830002 found a large reduction in unsupported time alongside very short steps.

The queue ran for 1 h 00 min 05 s from 00:46:34 to 01:46:39 UTC on 17 December 2026. Eleven fits completed 76 million training steps. The conditional 8M toe fit was skipped because its control showed no persistent toe support on either panel. The recorded model and normalization hashes matched for all eleven endpoints. All seven paired decisions and the skipped comparison were checked against the saved trial records. These are development results.

## Scheduled comparisons

Walks are counts out of 20, shown as control → repair. The event counts refer only to trials paired by initial state, gait and speed. A missing comparison carries no repair estimate.

| Track | Seed | Walks | Pairs | Target outcome | Decision |
|---|---:|---:|---:|---|---|
| Rapid | 710001 | 20 → 19 | 19 | 0 → 0 rapid events | No baseline symptom |
| Rapid | 710002 | 20 → 20 | 20 | 20 → 0 rapid events | Passed |
| Rapid | 710003 | 20 → 20 | 20 | 20 → 0 rapid events | Passed |
| Toe | 730001 | 17 → 20 | 17 | 17 → 0 toe events | Passed |
| Toe | 820001 | 20 → skipped | — | 0 toe events in 20 control walks | No baseline symptom |
| Flight | 830001 | 20 → 0 | 0 | All repair trials ended early | Gait failed |
| Flight | 830002 | 20 → 0 | 0 | 18 complete trials below the foot placement floor, 2 early endings | Gait failed |
| Flight | 830003 | 16 → 0 | 0 | All repair trials ended early | Gait failed |

### Rapid short steps

Seed 710002 reduced cadence from 5.10 to 3.95 steps/s and increased touchdown separation by 6.05 cm. Seed 710003 reduced cadence from 5.28 to 4.10 steps/s and increased separation by 5.70 cm. Both met the comparison against the common source as well. Mean unsupported time rose from 1.67% to 10.56% and from 2.09% to 11.43%, respectively. These are secondary observations. The three seeds share a starting policy.

### Persistent toe support

Seed 730001 reduced the mean of the per-trial median loaded heel heights from 14.70 to 0.24 cm. There were zero rapid-step events in all 20 repair trials. The separate development panel also showed 16 → 0 toe events in 16 matched pairs. This seed was selected after inspecting an earlier run. Seed 820001 supplied a fresh control, with no toe symptom on either panel. The two panels on 730001 provide evidence about starting states within one fit.

## Unsupported time and the 15 cm walking requirement

The 830001 and 830003 repair trials all ended within 1.69 s. For 830002, 18 repair trials lasted the full 8 s. The walking check combines left–right symmetry and a minimum median forward placement of 15 cm for each foot. The largest observed left–right asymmetry among the 18 completed trials was 0.83%, below the 25% limit. Both feet had median placements near 11.6 cm. A separate check of the recorded contact traces confirmed at least 22 placements per foot per trial, all at least 10 cm forward. Only the 15 cm requirement prevented these 18 trials from qualifying.

**Post hoc sensitivity analysis for 830002.** Removing only the 15 cm floor yielded 18 speed-matched pairs. Unsupported time fell from 18.30% to 0.76%, a 17.54 percentage point decrease (95.84% relative). Cadence rose from 3.25 to 6.64 steps/s and rapid-step events rose from 0/18 to 18/18. This result is sensitive to how walking is defined. The prespecified decision remains unchanged.

[Protocol](Protocol.md) · [Endpoint records](Endpoint-trials.csv) · [Reproduction script](../../../work/train5080/p4e19/verify_results.py)

The CSV contains 300 trials across 15 endpoint conditions, including archived controls. Fractions use a 0–1 scale, and distances are in meters. Empty values indicate unavailable measurements. The paired flag follows the original screen.
