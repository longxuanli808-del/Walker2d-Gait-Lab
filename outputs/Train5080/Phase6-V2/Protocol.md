# Phase 6 V2 · command-dependent gait rewards

Two parallel Walker2d-v5 development fits run from the completed Phase 4 checkpoints. Rapid-V2 uses R3 with PPO seed 710002. Toe-V2 uses T1 with PPO seed 840001. Each fit inherits network parameters, Adam moments and observation and reward statistics. Each adds 10 million transitions of continuous CPU PPO, 128 environments, 1,565 updates, learning rate 0.000075, batch size 256 and ten epochs. Both use unit command gain during training. The target ramps to the command over the first 500,000 transitions. The training saves checkpoints every 2 million transitions.

## Reward changes

For the base and case bonuses, progress scales with filtered speed divided by the active tracking target, clipped to [0, 1]. The length scale is the square root of the ratio of that target to 1.30 m/s. Step distance references multiply by this scale and time references divide by it. The 0.11 m smoothing width doubles for 50 actions (0.4 s) at each command change. Neutral targets retain the original references outside the transition window. Hard safety and gait detection limits stay unchanged.

- Rapid retains the directional penalties from Rapid-Slow after 4 million steps. Slow overshoot has weight 3 and fast undershoot has weight 2 over a rolling window of 25 actions. The placement and cadence rewards scale with the command.
- Toe retains the 2 cm criterion. Stance credit uses speed-adjusted loaded duration. After 2 million steps the additional tracking cost skips the first 250 actions of each episode, then has weight 0.5. During a fast command only, a lagging speed receives another 0.5 times the tracking cost.

## Evaluation

The archived Rapid-Slow and Toe-Start runs are the comparison points. First neutral rollouts and initial weights must match. Subsequent learning can diverge at the first cue change. Each final model receives the same 20 development starts and order schedule as its respective control. The frozen scorer uses input gain 1.25 for Rapid and 2 for Toe. A joint pass requires basic walking, absence of the case symptom, speed MAE at most 0.15 m/s and a fast–slow gap of at least 0.15 m/s on the same trial. Overall success requires at least 16 joint passes, no missing symptom measurements and no more than 10% recurrence among valid walks. A separate process rescores all traces. Other symptoms remain descriptive.

These bundled changes test the full configuration with one training seed per case. They cannot isolate individual effects. No Flight or Phase 7 jobs are scheduled.
