# Phase 4E.19 | Independent Walker2d repair screens

This development run contains 11 fixed fits and one conditional fit. Three CPU PPO fits may run concurrently with 128 environments per fit. Each rollout contains 50 control steps per environment, reduced to 25 at the end of a 2M block. Each update uses a minibatch size of 256 and ten epochs. Record all eight planned comparisons including unavailable controls. Review walking clips separately. The queue ends after numerical evaluation.

| Target | Training seeds | New steps | Primary comparison |
|---|---|---:|---|
| Rapid short steps | 710001, 710002, 710003 | 12M | Each R1-V3 vs archived R0 and the 8M source |
| Persistent toe support | 730001, 820001 | 16M or 24M | Matched T0 vs T1 |
| Unsupported time | 830001, 830002, 830003 | 48M | Matched F0 vs F1, both trained from scratch |

## Independent decisions

1. Walking Check. Each arm needs 16 of 20 complete valid walks. Retain progress, foot load, speed, torso posture, left and right balance, alternating support, slip, drag, regularity, lead exchange, symmetry and clearance checks. Unsupported time only affects the flight track. Use its original 20% walk ceiling and require at least 16 repair walks at or below 10% for its repair decision.
2. Repair Decision. Pair trials with identical initial states and at most 0.20 m/s speed difference. Require at least ten pairs. Evaluate the target using the fixed endpoint. Missing target data, a missing baseline symptom, an insufficient walking count and a missed target have separate labels. For rapid and toe require at least 30% affected among valid baseline walks and matched baseline walks, and no more than 10% affected on the repair side of the matched pairs.
3. Secondary Metrics. Save the other behaviors and hard landings separately. The live table shows the repair side of matched pairs. Missing measurements remain unavailable. The secondary outcomes cannot veto a target. Earlier results remain archived under their original protocols.

## Rapid short steps

Continue the 8M policy from seed 47401 for 4M steps at 0.000075, retaining Adam and normalization. Use the same R0 starting parameters and reset streams from 4E.17. R1-V3 (R3 in files) changes the multiplier for alternating loaded touchdown separation from 1.25 to 1.75. The credit rises from 14 to 30 cm and then saturates. Use starts 1710000–1710019. A rapid event requires over 5 steps/s with median touchdown separation below 30 cm. Require a cadence drop of at least 0.5 steps/s and a mean separation gain of at least 5 cm against both references. Keep the seed with no baseline event in the report.

## Persistent toe support

Use the 4E.18 T1 reward unchanged. Train new fits from scratch at 0.0003 for 8M steps with a restart from each fit's own 2M snapshot. Match 730001 to the archived 4E.17 F0 scored on both toe panels in 4E.18. This seed was selected after inspecting other results. Record it as exploratory. For the fresh seed 820001, run T1 only if T0 has at least 16 valid walks, complete heel measurements and at least 30% persistent toe support on both panels. Report a skipped comparison separately. Use 1720000–1720019 for the primary endpoint and 1721000–1721019 for supplementary assessment. An event occurs if either foot fails to lower its heel to 2 cm or less for two consecutive loaded samples during at least 80% of eligible stances.

## Unsupported time

Use the original 4E.16 rewards. Each F0 and F1 starts at step zero with its paired initialization and reset stream. Each fit restarts from its own 2M checkpoint and ends at 8M with learning rate 0.0003 throughout. No 4E.18 training state enters these fits. Run all six arms. Use starts 1830000–1830019. Require reductions of at least 5 percentage points and 50% relative to F0 on matched walks. Flag insufficient baseline headroom separately. It counts as an unsuccessful comparison among the three planned pairs.
