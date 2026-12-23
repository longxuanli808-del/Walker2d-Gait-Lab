# Phase 6 · Rapid short steps · E and F

Both arms restore the same 10M Rapid-V2 checkpoint, optimizer and normalization statistics. They restart the simulator on an identical reset sequence with PPO seed 710002 and physics seeds beginning at 711001. Both execute 2M additional transitions on 128 CPU environments (313 updates, rollout 50 with a final 25, learning rate 0.000075, 10 epochs, minibatch 256). The original command schedule is fully active throughout. Checkpoints are labeled by additional transitions. PPO counts 12M transitions at the endpoint.

Both policies keep the B reward with a new slope for the slow overspeed discount. Use 1.35 for E and 1.40 for F. The extra placement credit is discounted by min(0.50, slope × max(0, mean speed over 0.2 seconds − 1.10)) only after 25 consecutive actions under the 1.10 m/s command. There is no transition bonus. The original gait safeguards, speed cost and all other settings stay fixed. The starting policy, Adam, normalization and first rollout hashes must match the archived B run.

## Evaluation

Use 20 paired starts on the original schedule, followed by the opposite schedule at each start. Keep inference gain 1.25 and training gain 1.00. Rescore each saved trace independently. Only the original panel gives the primary decision. Each trial must walk, avoid rapid short steps, have MAE ≤ 0.15 m/s and a fast-minus-slow gap ≥ 0.15 m/s. Require at least 16 joint passes on the original 20 starts and complete Rapid scoring on valid walks with at most 10% Rapid faults. Other symptoms are descriptive only.

Report both order-specific pass counts, the number passing in both orders and all failures. If both candidates qualify, prefer balanced performance across orders. Reused starts and one fixed training seed support a development comparison. No follow-on training is scheduled.
