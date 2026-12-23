# Independent progression through the Walker2d comparison

## Admission

Each direction advances independently. Flight stays in its existing queue. Recheck the original 17- and 18-input archives, Preserve decisions, reviewed trajectories, checkpoint hashes and command orders. Both arms must complete three assessments of 20 trials on one common panel. Require at least one arm with 16 joint successes in 20 trials at the end of the additional 6M steps. The 2M and 4M assessments are diagnostics and cannot qualify a direction. Retain all outcomes and hold failed cases without retry.

Each fit continues the exact terminal checkpoint of its prior 2M fit. Retain Adam state, policy and normalization statistics. The 6M extension uses a learning rate of 0.000075 with 128 environments, rollout length 50 (25 at the end of each 2M block), minibatch 256 and ten epochs. There are no training restarts between assessments. Assessments use a separate process and a fresh panel shared by both arms for all three checkpoints.

- Rapid uses training seed 710002, initial environment seeds starting at 63,010,000 and evaluation starts 62,010,000 through 62,010,019. Control continues the earlier Rapid-Control fit and Variant continues the earlier Rapid-Variant fit. Require the same Rapid-A origin and matched first neutral rollout in those previous fits. The two continuations retain their respective weights and rewards. Only the Variant charges for exceeding the slow target or falling short of the fast target with a 2.0× coefficient after 25 consecutive actions at the same command.
- Toe uses training seed 840001, initial environment seeds starting at 63,020,000 and evaluation starts 62,020,000 through 62,020,019. Both fits start at the earlier Toe-Control checkpoint and keep the 1.5× tracking cost, heel reward and 1× command gain during training. Only the frozen Variant assessment applies 2× gain about 1.30 m/s. Require agreement of first rollouts, each checkpoint's policy weights, normalization statistics and neutral behavior. Treat duplicate fits as a check of identical training, never as multiple seeds.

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

Random anonymous IDs and a private assignment keep the arm names outside the scorer. Preserve every final trajectory. Require the same initial parameter digest and first rollout excluding rewards in all four fits. Do not rank intermediate checkpoints or replace poorly performing fits. Phase 5 may run four simultaneous fits. The comparison queue reserves its three slots for these checks and the prior Flight queue first. It adds new fits only once fewer than three reserved slots remain.

## Frozen scoring rules

For each direction, reserve 20 common starts, from 54,010,000 for Rapid and 54,020,000 for Toe. Use a separate scoring process with just the anonymous trajectory folders. Recompute the gait, per-target event and speed fields before revealing the assignment. Keep the same 8-second schedules, 35 speed windows and walking checks as in Phase 5. Report failed walks and other symptoms separately. Secondary symptoms cannot block a target-specific decision.

Fewer than 16 valid walks or unmeasured target events among valid walks make recurrence unassessable. At least 30% affected valid walks constitutes recurrence and at most 10% constitutes maintenance. Intermediate results are ambiguous. Joint success requires maintenance and at least 16 of the 20 trials passing gait and speed without the original symptom. Report F versus C, F versus H, and C versus U including their matched denominators. A zero-event reference leaves no room to show a lower observed event rate. No positive result is required.

Report each completed case independently. Hold other cases without affecting it. State clearly that automated review is separate from human review, generation settings may be unavailable and all observations concern selected individual examples.
