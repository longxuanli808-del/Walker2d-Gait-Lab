# Walker2d · Phase 4E.22 · Locked replication

## Decision before training

Run three new paired training seeds per target. Keep every planned seed, including controls without a target, failed walking and skipped repairs. A target clears the numerical replication check when all three pairs pass. This retains the three-seed decision from 4E.16 and the independent outcome rules from 4E.19–21. Other behaviors remain secondary. A technical failure leaves that comparison unresolved. No seed replacement, checkpoint selection, threshold tuning or automatic progression to Phase 5 is permitted in this run.

| Target | Seeds | Arms | New steps per arm | Evaluation starts |
|---|---|---|---:|---|
| Rapid short steps | 910101, 911101, 912101 | R0 and R3 (V3 repair) | 4M | 2910000–2910019 |
| Persistent toe support | 920101, 921101, 922101 | T0 and eligible T1 | 8M | 2920000–2920019 |
| Excessive unsupported time | 930101, 931101, 932101 | F0 and F1 (gradual penalty) | 8M | 2930000–2930019 |

The panels are disjoint from training streams and previously recorded evaluation starts. They are shared across the three replicates of a given target. Both arms of a pair use the same initial policy and training reset block starting at the training seed. Each panel consists of repeated tests of a fixed model. It supplies 20 starts, not 20 training replicates.

## Conditions

Use the locked Windows CPU environment for Walker2d-v5 with PPO, 128 synchronous environments and four physics workers per fit, at most three fits at once. Use the bilateral policy, 64 × 64 hidden layers, pooled normalization, discount 0.99, GAE 0.95, ten epochs, batch size 256 and rollouts of 50 steps per environment. Use 25 steps on the last update of each 2M block. Save checkpoint and normalization every 2M. Only the terminal model is scored on the new panel. Previews use separate starts. The maximum budget is 120M new transitions across 18 fits. Each skipped T1 removes 8M.

- Rapid continues the 8M source model trained with seed 47401 in both arms for 4M steps at 0.000075. Retain Adam and normalization. Use the 4E.17 R0 and 4E.19 V3 rewards. Score the source once on the same fresh panel. The conclusion applies to new continuations of this particular policy.
- Toe trains fresh T0 and T1 policies at 0.0003 for 8M steps. Use the 4E.20 base reward and 4E.21 heel reward. Start T1 only after T0 qualifies on the locked panel. An ineligible T0 counts against replication and its repair is skipped.
- Flight trains F0 and F1 from paired initializations at 0.0003 for 8M steps. F1 ramps only the added unsupported-foot penalty over the first 2M transitions, then holds it fixed for 6M. Both Toe and Flight reload their own 2M state, including the optimizer and normalization.

## Measurements

Use the unchanged 4E.20 gait detector. Evaluate deterministic actions for eight seconds and score the final seven seconds. Require at least 16 valid walks out of 20 per arm and at least ten valid same-start pairs within 0.20 m/s. All unsuccessful walks remain in the walking denominator. Record secondary symptoms and hard landings separately. A failed walk supplies no target estimate.

- Rapid and Toe require complete target measurements, at least 30% affected control walks among valid walks and among matched pairs, and at most 10% affected repair walks among matched pairs.
- Rapid requires over five steps/s and median forward placement below 0.30 m to flag the behavior. Require at least 0.5 steps/s lower cadence and a mean placement gain of at least 5 cm. Apply the same comparison against the shared source.
- Toe flags a walk if either foot misses heel lowering during at least 80% of usable stances. Lowering requires two consecutive loaded samples at or below 2 cm. The heel proxy measures geometry and whole-foot force.
- Flight alone applies the 20% ceiling for a valid walk. Require at least 16 repair walks at or below 10%, and reductions of at least five percentage points and 50% relative in paired mean unsupported time. The share exceeding 10% in F0 is descriptive.

Validate hashes, optimizer budgets, initial parameters, paired rollout digests and recorded outcomes. Summarize all attempts separately by direction. The numerical decision does not establish overall gait quality or recurrence. Anonymized gait review is a separate assessment. No subsequent reward edit or R2 trial is run here.
