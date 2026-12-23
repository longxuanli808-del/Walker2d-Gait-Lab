# Walker2d | Phase 6 matched training and Phase 7 recurrence evaluation

The two fixed-seed cases run independently with up to three concurrent CPU PPO fits. Retain every endpoint. Do not repeat, promote intermediate policies, include the earlier development evaluations in the denominators, or rerun Flight.

| Case | Phase 4 source | PPO seed | First training reset | New steps per arm | Evaluation command gain | First held-out start |
|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | R3 | 710002 | 711001 | 12,000,000 | 1.25 | 68010000 |
| Persistent toe walking | T1 | 840001 | 840001 | 10,000,000 | 2.00 | 68020000 |

## Assignment

U keeps the repaired walking reward. C sees the current reward and original Preserve feedback. H adds chronological repair history. F adds the same history under structured headings. Each editor receives the same current task and adapter specification within a case. Each prompt has one fresh isolated Codex call. Archive the prompt hashes, raw replies and runtime information on the Mac. The editor record hash is in the plan. The ranges for the speed and action change weights are [0, 1] and [0, 0.10]. Repeated edits are retained and do not constitute independent replications. Random identifiers hide arm names from scoring. Reveal each track only after all four verified endpoints are available.

## Training

The eight fits start from the pinned policies with Adam moments and normalization. The additional command feature has zero starting weights. Use 128 environments per fit, learning rate 0.000075, 10 epochs, minibatch 256, rollout 50 with 25 at 2M boundaries, and unit training gain. Save every 2M transitions. Match policy, Adam, statistics and non-reward first rollout within case. U uses the same training and evaluation schedule.

The reference interpolates from 1.30 toward the command with the speed weight times the first 500k ramp. The walking bonuses use the active target, scaling soft length and duration references by the square root of its ratio to 1.30 and the reciprocal, respectively. At a target category change, double the 0.11 m consistency width for 50 actions. Keep all hard thresholds fixed. Multiply the additional speed costs below by the speed weight. An edit of zero in both fields retains the original fixed reference and removes all additional costs.

- Rapid follows the V2 schedule. Starting at 4M, penalize mean slow overshoot by 3 and fast undershoot by 2 over 25 consecutive actions at a single command. At 10M reload each arm's own checkpoint, preserving the policy, optimizer and statistics. Restart the simulator and random streams as in development E. In the last 2M transitions discount only the current extra placement credit by the smaller of 0.50 and 1.35 times positive slow overshoot, scaled by the speed weight.
- Toe follows V2 continuously. After 2M skip the first 250 actions of each episode then charge half the tracking shortfall, doubled for a lagging fast command. Retain the 2 cm criterion and stance repair.

## Endpoint evaluation

Apply gain only to the normalized speed deviation. For each track use 20 common new initial states, alternating slow-first and fast-first in equal numbers. Each trial has four two-second blocks, neutral, the two speed cues in assigned order, and neutral again. A separate process recomputes scores from saved trajectories without arm labels. Report each track as soon as its four arms are verified.

Joint success requires normal walking, no original target fault, speed MAE at most 0.15 m/s and fast-minus-slow response at least 0.15 m/s. Other symptoms remain descriptive. Maintenance requires at most 10% affected valid walks. At least 30% indicates recurrence. Intermediate rates remain ambiguous. Fewer than 16 valid walks or missing target measurements prevent a recurrence decision. A pass requires maintenance and at least 16 joint successes. Report paired F vs C, F vs H and C vs U with common scored walks and all 20 joint outcomes. A zero-event reference leaves no observed reduction to demonstrate. These are selected fixed-seed cases, with no cross-seed inference.
