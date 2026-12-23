# Phase 6 · Rapid short steps · D vs archived C

D restores the same 10M Rapid-V2 checkpoint, optimizer and normalization statistics. D restarts the simulator on an identical reset sequence with PPO seed 710002 and physics seeds beginning at 711001. D executes 2M additional transitions on 128 CPU environments (313 updates, rollout 50 with a final 25, learning rate 0.000075, 10 epochs, minibatch 256). The original command schedule is fully active throughout. Checkpoints are labeled by additional transitions. PPO counts 12M transitions at the endpoint.

Use archived C as the matched control. Both runs discount the additional placement bonus when the slow cue is active and the last 25 actions have all been under that cue. Discount fraction = min(0.50, 1.50 × max(0, mean speed over 0.2 seconds − 1.10)). This is 30% at 1.30 m/s and saturates at about 1.4333 m/s. It affects each current payout without changing the stored bonus. The V2 dynamic step references, heel-independent Rapid objective, gait safeguards and speed penalties stay unchanged. The first rollout is neutral, and its policy, optimizer, normalization and rollout hashes must match.

D adds one training reward after a 1.50 to 1.10 m/s transition. For the first second only, once a full 25-action window has elapsed under the new cue, the bonus per eligible step is 0.60 × max(0, 1 − |mean velocity − 1.10| / 0.40). At 125 Hz this covers actions 25 to 125 inclusive. The window resets at cue changes and episode boundaries. The bonus is zero for other transitions. Evaluation does not use shaping rewards.

## Evaluation

Compare final frozen checkpoints on the same 20 development starts and command orders as Rapid-V2. Use the existing 1.25 inference gain, unit training gain, and a separate process for independent rescoring. A trial requires basic walking, no rapid-short-step fault, speed MAE ≤ 0.15 m/s, and fast minus slow mean speed ≥ 0.15 m/s. The policy requires 16 joint passes out of 20, complete measurements on valid walks, and a Rapid fault rate ≤ 10% among valid walks. Other symptoms remain descriptive. Compare D with archived C on matched valid starts, and report every failed trial. This fixed-seed comparison does not test generalization across training seeds. No other cases or phases are scheduled.

Repeat the frozen assessment with opposite orders at the same 20 starts to diagnose transition response. Only the original panel determines the primary outcome. Report each order across both panels, including speed in the first second of the slow cue.
