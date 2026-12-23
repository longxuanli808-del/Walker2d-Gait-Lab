# Why did two walkers miss the speed check?

The main issue was insufficient speed separation. In the short-step and toe cases, 78 of 80 evaluation trials produced a valid walk. All 78 retained their own repair and 77 met the mean absolute speed error limit. None met the 0.15 m/s fast–slow threshold. Both short-step policies ended early on start 56010001.

## Original Phase 5 results

Speeds are in m/s. Each row uses 20 paired starts under one selected training seed. Speed means and maxima use valid walks. Commands were 1.10 and 1.50 m/s. A retained the speed-error cost and B multiplied it by 1.5. Flight-B is a passing reference with a different starting policy.

| Model | Walk | Kept | Slow | Fast | Gap | Largest gap | Joint |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rapid-A | 19 | 19 | 1.3402 | 1.3801 | 0.0399 | 0.0648 | 0 |
| Rapid-B | 19 | 19 | 1.3510 | 1.3730 | 0.0221 | 0.0435 | 0 |
| Toe-A | 20 | 20 | 1.3239 | 1.3733 | 0.0495 | 0.0573 | 0 |
| Toe-B | 20 | 20 | 1.2908 | 1.3596 | 0.0688 | 0.0776 | 0 |
| Flight-B | 20 | 20 | 1.2210 | 1.3820 | 0.1610 | 0.1784 | 19 |

Rapid-B showed a smaller gap than A on 16 of 19 matched valid walks. All 38 valid Rapid trials exceeded 1.30 m/s during the slow block. Toe-B improved on A in 20 of 20 matched trials. It slowed down in both blocks, with a larger slowdown during the slow command. These are within-policy comparisons. They do not establish reproducibility across training seeds.

## Held commands with the policy frozen

From the same initial state, each run used 1.30 m/s for 2 s. We checked that the state at the switch was identical, then compared three separate runs holding 1.10, 1.30 or 1.50 for 6 s. Gaps use fast minus slow for complete trios. These tests describe timing only. They do not change the 2 s scoring rule.

| Model | Complete trios | Gap at 0–2 s | Gap at 2–4 s | Gap at 4–6 s |
|---|---:|---:|---:|---:|
| Rapid-A | 19 | 0.0526 | 0.0683 | 0.0665 |
| Rapid-B | 19 | 0.0241 | 0.0313 | 0.0298 |
| Toe-A | 20 | 0.0529 | 0.0611 | 0.0597 |
| Toe-B | 20 | 0.0726 | 0.0806 | 0.0829 |
| Flight-B | 20 | 0.1664 | 0.1817 | 0.1823 |

## Command sensitivity and fixed speed scaling

For each archived valid walk we sampled the same physical state every five actions after 1 s, then changed only the command. Action RMS is the root mean square difference between the six clipped action outputs at 1.10 and 1.50. Playback reproduced the stored actions to within 0.000002. Action sensitivity is a diagnostic. It does not directly measure forward motion.

| Model | States | Action RMS | Slow samples below 1.30 and above zero | Mean change in progress factor |
|---|---:|---:|---:|---:|
| Rapid-A | 3325 | 0.0327 | 1.16% | 0.00003 |
| Rapid-B | 3325 | 0.0373 | 0.84% | 0.00058 |
| Toe-A | 3500 | 0.0481 | 21.82% | 0.00199 |
| Toe-B | 3500 | 0.0629 | 57.26% | 0.01161 |
| Flight-B | 3500 | 0.0947 | 93.66% | 0.05864 |

Positive gait terms use a progress factor capped at a filtered velocity of 1.30 m/s. The last column recomputes that factor on the same slow-block trajectories with a 1.10 cap. This measures direct exposure to the proposed change. It cannot predict the effect of retraining. The original progress factor was already saturated for almost all slow samples in Rapid.

## Input sensitivity probe only

We doubled the normalized command feature’s deviation from its 1.30 reference during inference. The original command, physics, timeline and score were unchanged. We checked the first 250 actions against the archived run. The amplified feature lies outside the original training range. This diagnostic cannot qualify any arm for Phase 6.

| Model | Original gap | Probe gap | Kept /20 | Joint /20 |
|---|---:|---:|---:|---:|
| Rapid-A | 0.0399 | 0.0811 | 19 | 0 |
| Rapid-B | 0.0221 | 0.0432 | 19 | 0 |
| Toe-A | 0.0495 | 0.0953 | 20 | 0 |
| Toe-B | 0.0688 | 0.1386 | 20 | 1 |

## Next controlled tests, proposed only

- Rapid 710002. Copy the A endpoint twice. Keep one copy unchanged. In the other, after the first 0.2 s of each slow block, subtract 0.5 times the positive excess of trailing 0.2 s speed above 1.10 m/s per action. Keep the fast and neutral rewards unchanged. The coefficient is an exploratory setting.
- Toe 840001. Copy the B endpoint twice. Keep the B tracking cost in both arms. Compare the original command input with a 2× deviation around 1.30 during both training and inference. Preserve the actual target and independent scorer. Test whether learning with that input improves valid speed separation.
- Use equal budgets of 2M additional steps per arm, unchanged PPO settings and the fixed training seed per direction. Pair simulator resets and 20 fresh evaluation starts within each case. Freeze the design before fitting. Require 16/20 trials with valid gait, no target recurrence, speed MAE ≤ 0.15 and gap ≥ 0.15. Report the other faults separately. Keep any future development variant separate from existing Phase 6 conditions.

These diagnostics do not identify a unique cause. No weights were updated. [Per-trial diagnostics](ProbeTrials.csv) · [Original endpoint report](../Summary.md) · [Held-command records](HeldCommands.json) · [Same-state records](SameState.json) · [Gain probe](DiagnosticOnlyInputGain2.json)
