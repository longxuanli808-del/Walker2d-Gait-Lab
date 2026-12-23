# Walker2d · Phase 4E.18 results

**All 10 fits completed in 34 min 57 s.** The queue used 44 million new steps from 23:45:42 UTC on December 16 to 00:20:39 UTC on December 17, 2026. The seven numerical decisions were recomputed from recorded trials. All final model and normalization hashes matched their records.

## Persistent toe support · 1 of 1 passed the target screen

On seed 720003, all 20 endpoint trials in each arm passed the strict walking checks and matched for speed. The repair eliminated persistent toe support. Every repaired trial exhibited rapid short steps. The same pattern occurred on a separate set of 20 development starts.

| Matched endpoint statistic | T0 | T1 |
|---|---:|---:|
| Persistent toe support | 20/20 | 0/20 |
| Rapid short steps | 0/20 | 20/20 |
| Mean cadence, steps/s | 3.08 | 6.01 |
| Mean of median foot separation at touchdown, cm | 35.55 | 16.65 |
| Mean of median heel heights under foot load, cm | 15.94 | 0.17 |
| Hard landings | 0/20 | 0/20 |

The toe screen tracks rapid steps as a secondary outcome. T0 and T1 were trained separately from the same initialization. This comparison shows an adverse change in another gait metric. Establishing recurrence would require evidence that a previously corrected behavior returned in the same policy lineage. Only one training seed was tested.

## Rapid short steps · 0 of 3 met all criteria

| Seed | Valid walks R0 → R1-V2 | Matched pairs | Affected in pairs | Cadence, steps/s | Separation gain | Reason for missing the screen |
|---|---:|---:|---:|---:|---:|---|
| 710001 | 20 → 20 | 20 | 0 → 0 | 4.72 → 4.15 | 3.24 cm | Symptom absent in control and gain below 5 cm |
| 710002 | 20 → 14 | 14 | 14 → 0 | 5.10 → 3.97 | 6.43 cm | Fewer than 16 valid repair walks |
| 710003 | 20 → 20 | 20 | 20 → 0 | 5.28 → 4.63 | 2.85 cm | Gain below 5 cm. The source comparison also missed the cadence target. |

For 710002, the six excluded repair trials all completed. Each exceeded the 10% unsupported-time limit, ranging from 10.09% to 10.40%. The other gait checks passed.

## Unsupported time · 0 of 3 met both reduction targets

Both arms continued from the same 8M control policy for 4M additional steps per fit. The means use identical starts with valid walks and a speed difference of at most 0.20 m/s.

| Seed | Valid walks F0 → F1 | Pairs | F0 mean | F1 mean | Reduction in percentage points |
|---|---:|---:|---:|---:|---:|
| 810001 | 19 → 19 | 18 | 7.03% | 6.98% | +0.05 |
| 810002 | 18 → 18 | 16 | 6.56% | 6.95% | −0.39 |
| 810003 | 18 → 17 | 15 | 7.12% | 7.28% | −0.16 |

The thresholds were a 5 percentage point reduction and a 50% relative reduction. The results apply to continuation from the selected source. Earlier training from scratch tested a different procedure.

[Evaluation table](Evaluations.csv) · [Protocol](Protocol.md) · [Previous results](../Phase4E17/Results.md)
