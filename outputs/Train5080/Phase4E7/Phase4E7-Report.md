# Walker2d | Rapid short steps

Phase 4E.7 · done · 10/10 checkpoint evaluations collected · training seed 47401

## Primary result at 10 million steps

- **B** · 19/20 walks, 19 matches to R0. Unmet criteria include residual event rate, cadence reduction, lead increase.
- **C** · 6/20 walks, 6 matches to R0. Unmet criteria include walking, strict walking, match count.
- **A → B** · Affected walks changed from 15/15 to 15/15. Cadence changed by -0.02 steps/s and lead by +1.11 cm.
- **B → C** · Affected walks changed from 6/6 to 0/6. Cadence changed by -1.63 steps/s and lead by +18.12 cm.

At 2M, B matched A on policy parameters, Adam state, normalization statistics and all 20 recorded trajectories.

R0 is the frozen fault baseline. A is the previous 2M repair attempt. B retains the reward used for A. C adjusts the reward for alternating foot contacts according to spacing and time between steps. Both new fits begin from scratch. Each comparison uses the same 20 initial states (460000–460019). Only 10M is the primary endpoint. Earlier rows describe training progress.

## Walking and rapid short steps

| Fit | Steps | Full 8 s | Walks | Affected / walks | Speed (m/s) | Steps/s | Lead (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| R0 | 2M | 20/20 | 20/20 | 20/20 | 1.420 | 5.313 | 17.440 |
| A | 2M | 16/20 | 16/20 | 16/16 | 1.308 | 5.198 | 15.811 |
| B | 2M | 16/20 | 16/20 | 16/16 | 1.308 | 5.198 | 15.811 |
| C | 2M | 0/20 | 0/20 | — | — | — | — |
| B | 4M | 2/20 | 2/20 | 0/2 | 1.348 | 4.493 | 19.434 |
| C | 4M | 2/20 | 2/20 | 0/2 | 1.296 | 3.322 | 35.113 |
| B | 6M | 20/20 | 20/20 | 0/20 | 1.313 | 4.462 | 19.074 |
| C | 6M | 16/20 | 16/20 | 0/16 | 1.318 | 3.360 | 35.409 |
| B | 8M | 20/20 | 20/20 | 20/20 | 1.305 | 5.109 | 16.675 |
| C | 8M | 19/20 | 19/20 | 0/19 | 1.355 | 3.402 | 35.907 |
| B | 10M | 19/20 | 19/20 | 19/19 | 1.344 | 5.181 | 16.921 |
| C | 10M | 9/20 | 6/20 | 0/6 | 1.313 | 3.550 | 35.044 |

A valid walk must finish eight seconds and satisfy all eleven walking checks. The last seven seconds determine the gait measures. The target requires more than 5 steps/s and median forward foot separation under 30 cm at touchdown. Only passing walks enter the means and event counts. A dash means the measure is unavailable.

## Repair screen against the frozen 2M baseline

Both fits need at least 16/20 walking passes. At least 10 same-start pairs must walk at speeds within 0.20 m/s. The event must occur in at least 30% of matched R0 walks and at most 10% after the edit. Cadence must decrease by at least 0.50 steps/s and foot separation must increase by at least 5 cm, with no new hard landings.

| Fit | Steps | Matched | R0 affected | Fit affected | Δ steps/s | Δ lead (cm) | Unmet checks |
|---|---:|---:|---:|---:|---:|---:|---|
| B | 2M | 16 | 16/16 | 16/16 | -0.114 | -1.627 | residual event rate, cadence reduction, lead increase |
| C | 2M | 0 | — | — | — | — | Walking and match count |
| B | 4M | 2 | 2/2 | 0/2 | -0.826 | +2.013 | walking, strict walking, match count, lead increase |
| C | 4M | 2 | 2/2 | 0/2 | -1.996 | +17.686 | walking, strict walking, match count |
| B | 6M | 20 | 20/20 | 0/20 | -0.850 | +1.634 | lead increase |
| C | 6M | 16 | 16/16 | 0/16 | -1.953 | +17.971 | Met all checks |
| B | 8M | 20 | 20/20 | 20/20 | -0.204 | -0.765 | residual event rate, cadence reduction, lead increase |
| C | 8M | 19 | 19/19 | 0/19 | -1.910 | +18.467 | Met all checks |
| B | 10M | 19 | 19/19 | 19/19 | -0.132 | -0.518 | residual event rate, cadence reduction, lead increase |
| C | 10M | 6 | 6/6 | 0/6 | -1.763 | +17.603 | walking, strict walking, match count |

## Matched comparisons

A → B compares the fixed 2M reference with each B checkpoint under the same reward. B → C compares rewards at equal training budgets. Each row uses its own matching starts. Changes are right minus left. Small matched sets can be unrepresentative.

| Contrast | Steps | Matched | Left affected | Right affected | Δ steps/s | Δ lead (cm) | Δ speed (m/s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A → B | 2M | 16 | 16/16 | 16/16 | +0.000 | +0.000 | +0.000 |
| B → C | 2M | 0 | — | — | — | — | — |
| A → B | 4M | 2 | 2/2 | 0/2 | -0.705 | +3.621 | +0.039 |
| B → C | 4M | 1 | 0/1 | 0/1 | -1.166 | +15.695 | -0.050 |
| A → B | 6M | 16 | 16/16 | 0/16 | -0.735 | +3.250 | +0.005 |
| B → C | 6M | 16 | 0/16 | 0/16 | -1.103 | +16.351 | +0.004 |
| A → B | 8M | 16 | 16/16 | 16/16 | -0.089 | +0.865 | -0.004 |
| B → C | 8M | 19 | 19/19 | 0/19 | -1.706 | +19.230 | +0.051 |
| A → B | 10M | 15 | 15/15 | 15/15 | -0.017 | +1.111 | +0.036 |
| B → C | 10M | 6 | 6/6 | 0/6 | -1.630 | +18.119 | -0.031 |

The 20 evaluation starts probe a single training seed. Reusing these starts across checkpoints does not establish cross-seed reliability. The frozen fault baseline remains at 2M, so the B → C comparison is the direct equal-budget contrast. Recurrence has not been tested.

[Summary](Phase4E7-Summary.csv) · [Walking checks](Phase4E7-Checks.csv) · [Pairs](Phase4E7-Pairs.csv) · [Episodes](Phase4E7-Episodes.csv)
