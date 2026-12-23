# Phase 5 · Targeted speed adaptation

Two separate development comparisons start from the previous 4M adaptation endpoints. Rapid reuses Rapid-A (seed 710002). Toe reuses Toe-B (seed 840001). Preserve both historical attempts. Flight continues in its own Phase 6 queue. These new comparisons do not change that queue or its scores.

| Case | Control | Variant |
|---|---|---|
| Rapid short steps | Original tracking cost | During the slow command, from its 25th action onward, subtract 0.5 times the positive part of the trailing 25-action mean forward speed minus 1.10 m/s. Clear the window outside slow commands and on reset. |
| Persistent toe support | Keep the 1.5× tracking error cost | Keep that cost and double the normalized command feature's deviation from its value at 1.30 m/s, in training and evaluation. The command and scoring target stay unchanged. |

Rehydrate the original policy, normalization statistics and Adam state. Each arm runs for 2M new transitions with CPU PPO, 128 environments, four workers, rollout length 50 (final 25), minibatch 256, ten epochs, gamma 0.99, GAE 0.95, learning rate 0.000075. Preserve all gait and symptom terms. Two jobs may run concurrently with the separate Flight comparison. Run Control first and Variant second within each direction. Paired simulator resets start at 59,010,000 and 59,020,000 respectively. Check matching initial parameter digests, first 50 actions and reward-inclusive rollout hashes under the initial neutral command. Validate the treatment at the later command switches separately.

Score the final checkpoint only. For each pair, use 20 shared fresh starts beginning at 58,010,000 or 58,020,000. Use the original 8 s trial, 1.30, 1.10, 1.50 and 1.30 m/s for 2 s each, reversing the two middle commands on odd trials. Evaluate 35 nonoverlapping 0.2 s windows after the first second. A success requires valid walking, absence of the target symptom, mean absolute speed error at most 0.15 m/s and mean fast minus slow velocity at least 0.15 m/s. Other symptoms remain descriptive. The same policy must pass at least 16 of 20 trials. A case can advance after both arms finish, either passes and the earlier baseline, retention, review and integrity checks hold. Neither new development endpoint replaces the separate Phase 4 starting model in the downstream comparison. Keep all results, including failed arms.

These variants were chosen using earlier development outcomes. Each comparison covers a single training seed. A positive screen provides evidence of feasibility under the specified intervention. It does not establish reproducibility or a history effect.
