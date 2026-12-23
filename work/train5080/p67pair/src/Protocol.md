# Independent progression through the Walker2d comparison

## Admission

Two separate admission tests use fresh matched starts. Flight stays in its original queue. Recheck the original 17- and 18-input archives, Preserve decisions, reviewed trajectories, checkpoint hashes and command orders. Both arms must complete all 20 trials per case. Admission requires at least one arm with 16 of 20 joint successes. Retain both outcomes. Hold failed cases without retry.

- Rapid uses starts 60,010,000 through 60,010,019. Replay the stored Control and evaluate one new 2M-step Variant. Both fits originate from Rapid-A, use training seed 710002 and start their training resets at 59,010,000. Require equal initial weights, normalization, Adam provenance and first neutral rollouts including rewards. The Variant adds a symmetric 2.0× charge for exceeding the slow target or falling short of the fast target, once 25 consecutive actions follow the same command.
- Toe uses starts 60,020,000 through 60,020,019. Replay the same frozen Toe-Control endpoint at input gains of 1 and 2 about 1.30 m/s. Require matching normalization, policy hashes, and neutral actions before the first command switch. The earlier exploratory results do not count toward this admission test.

The speed interventions test feasibility and fall outside the editor bounds. An eligible result allows a four-way comparison using the original repaired controller. Editors receive only the original Preserve feedback and the information specified below. Keep all targeted development results hidden from them. An admission failure provides no estimate of recurrence.

## Reward editor

Use a fresh, isolated Codex session for every non-control prompt with the same inherited model and runtime settings. The editor gets exactly one attempt to return the two bounded costs. Retain prompt, reply, digest, agent identifier, available generation settings and any invalid response. Settings and token counts unavailable in this interface must remain marked unavailable. No new external API or chat history. Invalid output is recorded and blocks that four-way comparison for review. Preserve identical valid edits as returned.

| Arm | Input |
|---|---|
| U | Fixed repaired reward with both costs zero. No editor call. |
| C | Active repaired reward, common instructions and current Preserve evaluation. |
| H | C plus the history in chronological prose. |
| F | C plus the same history sentences under headings. |

The speed weight ranges from 0 to 1. Multiply it by the fraction of the first 500k steps completed, capped at one, to shift only the tracking-error reference from 1.30 to the current command. The motion weight ranges from 0 to 0.10 and penalizes squared action changes. The Respond calibration result is withheld from editors.

## Matched training

Each eligible direction has four 10M-step CPU PPO continuations from its completed Phase 4 repair (R3 or T1), retaining Adam and normalization, at learning rate 0.000075, 128 environments, 50 steps per rollout (25 at 2M boundaries), minibatch 256, ten epochs, and the same 18-input tied policy. Keep the original per-case environment reset blocks. Rapid uses seed 710002 and Toe uses 840001. The new speed input starts with zero weights, mean 1.30 and variance 0.02. All four fits within a case start identically. The comparisons are between these four rewards at equal budgets. The U control follows the same training procedure as C, H and F.

Random anonymous IDs and a private assignment keep the arm names outside the scorer. Preserve every final trajectory. Require the same initial parameter digest and first rollout excluding rewards in all four fits. Do not rank intermediate checkpoints or replace poorly performing fits. The new comparison consumes only slots left after reserving the earlier Flight queue and the targeted Phase 5 checks within a three-fit budget.

## Frozen scoring rules

For each direction, reserve 20 common starts, from 54,010,000 for Rapid and 54,020,000 for Toe. Use a separate scoring process with just the anonymous trajectory folders. Recompute the gait, per-target event and speed fields before revealing the assignment. Keep the same 8-second schedules, 35 speed windows and walking checks as in Phase 5. Report failed walks and other symptoms separately. Secondary symptoms cannot block a target-specific decision.

Fewer than 16 valid walks or unmeasured target events among valid walks make recurrence unassessable. At least 30% affected valid walks constitutes recurrence and at most 10% constitutes maintenance. Intermediate results are ambiguous. Joint success requires maintenance and at least 16 of the 20 trials passing gait and speed without the original symptom. Report F versus C, F versus H, and C versus U including their matched denominators. A zero-event reference leaves no room to show a lower observed event rate. No positive result is required.

Report each completed case independently. Hold other cases without affecting it. State clearly that automated review is separate from human review, generation settings may be unavailable and all observations concern selected individual examples.
