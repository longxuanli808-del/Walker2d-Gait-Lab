# Phase 6 · Rapid short steps · Paired continuation

**Both arms remain below 16/20.** B passed 14/20 trials and A passed 0/20. All B trials met the speed-gap threshold. Its 6 misses exceeded the per-trial MAE limit. Neither arm showed rapid short steps on any of the 20 starts.

Both policies started at Rapid-V2 (10M) and added 2M transitions each. Parallel training, evaluation and verification took 4 min 25 s. The same 20 starts were used for every policy. A kept the original reward. B reduced only the extra foot-placement bonus during slow overspeed.

## Frozen endpoints

| Policy | Walk /20 | Rapid faults / valid walks | Slow | Fast | Gap | MAE | Joint /20 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Rapid-V2 | 19 | 0/19 | 1.3780 | 1.5144 | 0.1363 | 0.1403 | 3 | Hold |
| Rapid-A | 20 | 0/20 | 1.4144 | 1.6331 | 0.2187 | 0.2211 | 0 | Hold |
| Rapid-B | 20 | 0/20 | 1.3559 | 1.5460 | 0.1901 | 0.1478 | 14 | Hold |

Speeds are in m/s and averaged over valid walks. Target speeds were 1.10 and 1.50. Each joint pass requires a valid walk without rapid short steps, MAE ≤ 0.15 and a gap ≥ 0.15 in that trial. At least 16 joint passes and at most 10% target faults among fully measured valid walks are required.

## Reasons for misses

- Rapid-V2 · Low gap (15), High MAE + Low gap (1), Early end (1). Secondary flags among 19 walks included 19 for flight and 0 for toe walking.
- Rapid-A · High MAE (19), High MAE + Low gap (1). Secondary flags among 20 walks included 8 for flight and 0 for toe walking.
- Rapid-B · High MAE (6). Secondary flags among 20 walks included 20 for flight and 0 for toe walking.

## Direct comparison

Across the 20 starts, B gained 14 joint passes and lost 0 relative to A. For the 20 starts where both walked, the table below isolates the matched speed differences.

| Metric (m/s) | A | B | B minus A |
|---|---:|---:|---:|
| Slow | 1.4144 | 1.3559 | -0.0585 |
| Fast | 1.6331 | 1.5460 | -0.0871 |
| Speed gap | 0.2187 | 0.1901 | -0.0285 |
| MAE | 0.2211 | 0.1478 | -0.0733 |
| Slow, first second | 1.4658 | 1.4000 | -0.0657 |
| Slow, final second | 1.3631 | 1.3117 | -0.0514 |

B reduced slow-target error in 20 of 20 paired valid trials.
B reduced gap shortfall in 1 of 20 paired valid trials.

## Speed errors by command

Each trial contributes 35 windows of 0.2 s after the first second is excluded. Slow and fast commands contribute 10 windows each. Neutral contributes 15. Each percentage is the share of absolute error within that row. The split by outcome is descriptive.

| Trials | Slow MAE (share) | Neutral MAE (share) | Fast MAE (share) | Overall MAE |
|---|---:|---:|---:|---:|
| A overall (20) | 0.3144 (40.6%) | 0.2026 (39.3%) | 0.1555 (20.1%) | 0.2211 |
| B overall (20) | 0.2559 (49.5%) | 0.1146 (33.2%) | 0.0894 (17.3%) | 0.1478 |
| B passes (14) | 0.2479 (49.9%) | 0.1120 (33.8%) | 0.0811 (16.3%) | 0.1420 |
| B misses (6) | 0.2744 (48.7%) | 0.1205 (32.0%) | 0.1089 (19.3%) | 0.1612 |

B reduced average tracking error by 33.2% relative to A. During B’s six misses, slow speed averaged 1.3744 m/s against 1.10. Errors during the other commands also contributed. The group mean cannot replace the per-trial check.

| B missed start | Command order | MAE | Excess over 0.15 | Speed gap |
|---|---|---:|---:|---:|
| 65010011 | fast first | 0.1534 | 0.0034 | 0.1692 |
| 65010005 | fast first | 0.1535 | 0.0035 | 0.1754 |
| 65010016 | slow first | 0.1565 | 0.0065 | 0.2265 |
| 65010010 | slow first | 0.1571 | 0.0071 | 0.2082 |
| 65010013 | fast first | 0.1610 | 0.0110 | 0.1961 |
| 65010003 | fast first | 0.1854 | 0.0354 | 0.2561 |

## Verification and scope

The initial policy, normalization statistics, optimizer state and first rollout hashes matched. A applied no discount. The B adjustment removed 27.9% of the accumulated slow-cue placement bonus during training. The scorer rechecked each saved trace. We also recomputed MAE and speed gaps from the archived 125 Hz positions.

These are fixed-seed development results. The 20 starts measure two trained policies. Retraining variability was not tested. The comparison with the parent also includes a simulator restart. The secondary detectors do not enter the Rapid decision.

[All trial records](Trials.csv) · [Protocol](Protocol.md) · [Verification summary](results.json)
