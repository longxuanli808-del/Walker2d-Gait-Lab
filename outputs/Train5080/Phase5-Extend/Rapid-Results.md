# Rapid short steps | Phase 5

**Held at Phase 5.** The variant passed 8 of 20 trials at the final checkpoint. The control passed none. Both retained the original repair on all 19 valid walks. No Phase 6 or 7 results exist for this case.

## Paired checkpoints

Each arm continued for 6 million transitions with training seed 710002. Both used the same 20 evaluation starts at all three checkpoints. Only the final checkpoint determined eligibility. Speeds are in m/s, averaged over valid walks.

| Arm | Added steps | Valid walks | Rapid-step events | Mean absolute error | Mean speed gap | Joint passes |
|---|---:|---:|---:|---:|---:|---:|
| Control | +2M | 20/20 | 0/20 | 0.1187 | 0.0737 | 0/20 |
| Control | +4M | 20/20 | 0/20 | 0.1175 | 0.0482 | 0/20 |
| Control | +6M | 19/20 | 0/19 | 0.1087 | 0.1016 | 0/20 |
| Variant | +2M | 20/20 | 0/20 | 0.0866 | 0.1455 | 8/20 |
| Variant | +4M | 20/20 | 0/20 | 0.0926 | 0.1454 | 8/20 |
| Variant | +6M | 19/20 | 0/19 | 0.1011 | 0.1541 | 8/20 |

Each trial requires valid walking, no rapid short steps, speed error at most 0.15 m/s and a fast-minus-slow speed gap of at least 0.15 m/s. A single arm must pass 16 of 20 trials. The gap threshold applies to each trial before averaging.

## Final variant assessment

The 19 valid walks all met the error limit. Eleven missed the speed gap and eight passed. Trial 4 ended early. Trials 5, 9 and 17 passed at all three checkpoints.

Seven of ten slow-first starts passed, compared with one of ten fast-first starts. The two orders used different starts, so the pattern alone cannot establish an order effect. Both schedules began and ended at 1.30 m/s, with 1.10 and 1.50 m/s in the middle. Each block lasted two seconds.

| Trial | Command order | MAE (m/s) | Gap (m/s) | Result |
|---:|---|---:|---:|---|
| 1 | Slow then fast | 0.1075 | 0.1488 | Gap below 0.15 |
| 2 | Fast then slow | 0.1021 | 0.1361 | Gap below 0.15 |
| 3 | Slow then fast | 0.0960 | 0.1709 | Pass |
| 4 | Fast then slow | — | — | Early termination |
| 5 | Slow then fast | 0.0977 | 0.1719 | Pass |
| 6 | Fast then slow | 0.1058 | 0.1276 | Gap below 0.15 |
| 7 | Slow then fast | 0.1115 | 0.1195 | Gap below 0.15 |
| 8 | Fast then slow | 0.0988 | 0.1415 | Gap below 0.15 |
| 9 | Slow then fast | 0.1009 | 0.1641 | Pass |
| 10 | Fast then slow | 0.0994 | 0.1482 | Gap below 0.15 |
| 11 | Slow then fast | 0.0943 | 0.1918 | Pass |
| 12 | Fast then slow | 0.1041 | 0.1480 | Gap below 0.15 |
| 13 | Slow then fast | 0.0990 | 0.1673 | Pass |
| 14 | Fast then slow | 0.1006 | 0.1371 | Gap below 0.15 |
| 15 | Slow then fast | 0.1019 | 0.1474 | Gap below 0.15 |
| 16 | Fast then slow | 0.0957 | 0.1676 | Pass |
| 17 | Slow then fast | 0.1014 | 0.1687 | Pass |
| 18 | Fast then slow | 0.1000 | 0.1477 | Gap below 0.15 |
| 19 | Slow then fast | 0.0969 | 0.1779 | Pass |
| 20 | Fast then slow | 0.1082 | 0.1459 | Gap below 0.15 |

[All 120 trial records](Rapid-Trials.csv) · [Evaluation decision](../Phase67-Extend/Rapid.gate.json) · [Protocol](Protocol.md)
