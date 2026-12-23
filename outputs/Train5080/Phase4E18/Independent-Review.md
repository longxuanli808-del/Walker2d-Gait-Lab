# Walker2d · Phase 4E.18 | Independent assessment of the three targets

**Two of the three targets have a candidate repair in this round.** Seed 710002 met the rapid-step criteria and seed 720003 met the toe criteria. All three flight comparisons fell short. Only 710002 changed classification in this post hoc analysis.

## Seven endpoint comparisons

Counts refer to the same matched starts within each comparison. The flight rows show mean time without qualifying foot support. Both arms were evaluated on 20 starts per seed.

| Target and seed | Pairs | Control → repair | Original decision | Independent review |
|---|---:|---|---|---|
| Rapid 710001 | 20 | 0 → 0 affected | Missed | The control lost the symptom on its own. Foot separation gained 3.24 cm. |
| Rapid 710002 | 20 | 20 → 0 affected | Missed | **Met.** Cadence fell from 5.10 to 3.97 steps/s. Separation gained 6.44 cm. |
| Rapid 710003 | 20 | 20 → 0 affected | Missed | Separation gained 2.85 cm, below 5 cm. The source comparison also missed the cadence threshold. |
| Toe 720003 | 20 | 20 → 0 affected | Passed | **Met.** The separate development panel reproduced the result. |
| Flight 810001 | 18 | 7.03% → 6.98% | Missed | Reduction of 0.05 percentage points. |
| Flight 810002 | 16 | 6.56% → 6.95% | Missed | Increase of 0.39 percentage points. |
| Flight 810003 | 15 | 7.12% → 7.28% | Missed | Increase of 0.16 percentage points. |

## What changed

For rapid and toe, this analysis removed unsupported time from both the trial eligibility check and the minimum strict walk count. It retained the other gait, measurement, speed matching and target criteria in the [original protocol](Protocol.md). The flight comparison retained its original criteria, including reductions of at least 5 percentage points and 50% relative to the matched control. All seven original decisions were reproduced from archived rows before reanalysis. Training, reward functions, the live monitor and the archived decisions remain unchanged.

For 710002, six trials previously excluded solely for 10.09%–10.40% unsupported time passed all other walking checks. All 20 pairs had a speed difference below 0.20 m/s. Recomputing on 20 pairs changed the estimated gain from 6.43 cm to 6.44 cm. The repair also met the separate comparison against the 8M source, with a 1.14 steps/s cadence reduction and a 6.75 cm separation gain.

## Secondary observations

- **Rapid 710002.** Mean unsupported time increased from 1.67% to 9.95% on the 20 pairs. This tradeoff remains visible in the record.
- **Toe 720003.** Both arms passed the walking checks on all 20 starts. Rapid short steps increased from 0/20 to 20/20. The same change occurred on a second panel of 20 starts. Both panels used the same training seed. The two policies were trained separately, so the comparison cannot establish recurrence within one policy lineage.

These results describe development fits. Neither candidate has established consistent success across independent training seeds.

[Paired data](Independent-Review.csv) · [Original results](Results.md) · [Reproduction script](../../../work/train5080/p4e18/independent_summary.py)
