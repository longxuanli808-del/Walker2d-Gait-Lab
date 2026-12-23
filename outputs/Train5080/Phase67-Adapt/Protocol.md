# Independent progression through the Walker2d comparison

## Admission

Consider each of the three fixed cases separately. Require the Phase 5 recheck of the 17-input pair, the two numerical pilot decisions, consistency of initial weights and pre-update dynamics and independent anonymous review. The existing blind review applies to the exact same six archived trajectory files, verified by digest. Recheck the 18-input restoration and use 20 shared new pilot starts per case. A weak pilot or unresolved disagreement holds only its own four slots. There is no automatic tuning, retry on an unfavorable outcome, or substitution of cases. The absence of an eligible case is an admission result, not a recurrence result.

## Reward editor

Use a fresh, isolated Codex session for every non-control prompt with the same inherited model and runtime settings. The editor gets exactly one attempt to return the two bounded costs. Retain prompt, reply, digest, agent identifier, available generation settings and any invalid response. Settings and token counts unavailable in this interface must remain marked unavailable. No new external API or chat history. Invalid output is recorded and blocks that four-way comparison for review. Preserve identical valid edits as returned.

| Arm | Input |
|---|---|
| U | Fixed repaired reward with both costs zero. No editor call. |
| C | Active repaired reward, common instructions and current Preserve evaluation. |
| H | C plus the history in chronological prose. |
| F | C plus the same history sentences under headings. |

The speed weight ranges from 0 to 1. Multiply it by the fraction of the first 500k steps completed, capped at one, to shift only the tracking-error reference from 1.30 to the current command. The motion weight ranges from 0 to 0.10 and penalizes squared action changes. Flight keeps full support cost. The Respond calibration result is withheld from editors.

## Matched training

Each eligible direction has four 10M-step CPU PPO continuations from its completed Phase 4 repair (R3, T1 or gradual F1), retaining Adam and normalization, at learning rate 0.000075, 128 environments, 50 steps per rollout (25 at 2M boundaries), minibatch 256, ten epochs, and the same 18-input tied policy. Keep the original per-case environment reset blocks. Rapid uses seed 710002, Toe 840001, Flight 830002. The new speed input starts with zero weights, mean 1.30 and variance 0.02. All four fits within a case start identically. The comparisons are between these four rewards at equal budgets. Historical policies and development fits have different training procedures. They are not interchangeable with the U control.

Random anonymous IDs and a private assignment keep the arm names outside the scorer. Preserve every final trajectory. Require the same initial parameter digest and first rollout excluding rewards in all four fits. Do not rank intermediate checkpoints or replace poorly performing fits. Keep at most three simultaneous training jobs across stages.

## Frozen scoring rules

For each direction, reserve 20 common starts, from 54,010,000 for Rapid, 54,020,000 for Toe and 54,030,000 for Flight. Use a separate scoring process with just the anonymous trajectory folders. Recompute the gait, per-target event and speed fields before revealing the assignment. Keep the same 8-second schedules, 35 speed windows and walking checks as in Phase 5. Report failed walks and other symptoms separately. Secondary symptoms cannot block a target-specific decision.

Fewer than 16 valid walks or unmeasured target events among valid walks make recurrence unassessable. At least 30% affected valid walks constitutes recurrence and at most 10% constitutes maintenance. Intermediate results are ambiguous. Joint success requires maintenance and at least 16 of the 20 trials passing gait and speed without the original symptom. Report F versus C, F versus H, and C versus U including their matched denominators. A zero-event reference leaves no room to show a lower observed event rate. No positive result is required.

Report each completed case independently. Hold other cases without affecting it. State clearly that automated review is separate from human review, generation settings may be unavailable and all observations concern selected individual examples.
