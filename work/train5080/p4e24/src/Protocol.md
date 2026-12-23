# Walker2d · 4E.24 and 4E.25

## Scope

Phase 4E.23 rescored all 56 saved checkpoints of 4E.22. Only one of three continued Rapid controls still had at least 30% affected valid walks at 2M, and none did at 4M. The screen now evaluates independent training from scratch, retaining the V3 reward. The comparison estimates the effect of training with a different reward from initialization. It does not estimate the effect of editing a trained policy. Earlier results remain unchanged.

## Schedule fixed before screening

Run three concurrent CPU fits at most. Assign each training seed its own block of 128 synchronous environment resets. Within each seed, initialize paired fits identically, verify the common first rollout excluding rewards, and reload each arm's own 2M checkpoint with its normalization and Adam state. Use PPO with bilateral 64 × 64 policy, learning rate 0.0003, 10 epochs, batches of 256, 50 steps per environment and a 25-step last rollout in each 2M block. Train every scheduled arm irrespective of its partner's gait. Retain ineligible comparisons, failures and both flight doses. No replacement seeds, threshold changes, early checkpoint substitution or automatic Phase 5.

| Track | Development seeds | Validation seeds | Development and validation start bases |
|---|---|---|---|
| Rapid | 2410101, 2411101 | 2510101, 2511101, 2512101 | 24010000, 25010000 |
| Toe | 2420101, 2421101 | 2520101, 2521101, 2522101 | 24020000, 25020000 |
| Flight | 2430101, 2431101 | 2530101, 2531101, 2532101 | 24030000, 25030000 |

4E.24 uses 16 fits of 4M steps each, with 10 development contrasts. Rapid shares its repair across controls. Flight shares its control across doses. Aggregate pass counts from this stage are descriptive. Freeze selection automatically before 4E.25. The latter uses 18 independent fits of 8M steps each and nine prespecified contrasts. The two phases have different budgets and separate starts. Validation measures each selected recipe even if screening is inconclusive. Three of three validation pairs must pass within each direction to clear numerical replication. A technical failure requires review.

## Development choices

- Rapid uses the 4E.7 control R0 and an alternative RB with the original shorter-range exchange credit from base_reward.cadence0. R3 retains the unchanged V3 code and loaded placement bonus. Choose the control using only its 4M results. Rank by number of seeds with at least 16 valid walks and at least 30% affected, number with at least 16 valid walks, total affected walks in qualifying seeds, total valid walks, then prefer R0. The edit compares full reward recipes.
- Toe preserves T0. T2 reduces the payout cap per stance from 3.0 to 0.6 and credits sustained heel lowering over four consecutive loaded samples. Increase the additional term over the first 2M steps and retain the per-episode warmup. T0 vs T2 is fixed.
- Flight keeps 75% of the prior geometric airborne cost in all three arms. Additional force-based costs are 0 for F0, 0.50 for F1 and 0.75 for F2. Ramp each additional cost linearly over 2M steps. Rank F1 and F2 by number of passes, number with 16 valid walks on each side plus 16 strict repairs and 10 matched pairs, then total drop in percentage points across those measurable pairs. Prefer F1 in a tie.

## Numerical checks

Evaluate only terminal policies on 20 consecutive starts per track. Measure the final seven seconds of each eight-second trial. Use the same frozen 4E.20 detector and paired decision functions. Require 16 of 20 valid walks per arm and 10 same-start valid pairs within 0.20 m/s. Gait failures cannot count as symptom resolution. Track other behaviors separately.

Rapid and Toe require an observable control event rate of at least 30% in valid and matched walks, complete measurement and a matched repaired rate at most 10%. Rapid requires cadence over 5 steps/s and median landing lead under 30 cm for a positive event, and requires at least 0.5 fewer steps/s and 5 cm more mean lead after the edit. Toe requires at least 80% missed lowering on either foot. Flight alone applies a 20% ceiling to valid walks and requires 16 repairs at or below 10%, an absolute decrease of at least 5 percentage points and a relative decrease of at least 50%. No claim of recurrence or anonymous visual acceptance is made.
