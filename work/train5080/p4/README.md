# Phase 4 | Walker2d repair screening

This archive covers experiment p4walk01. Use the run status, study specification and decision code together. The study screens candidates for a future test of recurrence. It has no R2 or history treatment.

## Reproduce the counts

Extract the archive. In its top directory run `python3 -B verify4.py .` with Python 3.10 or newer. On Windows use `python -B verify4.py .`. This check reads raw traces with the standard library. It never opens policy pickle files. SHA256SUMS lists hashes of the bundled files. A partial archive can verify only its completed pairs.

## Design and provenance

- training/p4walk01/study.json specifies the design. The rule executable is protocol.py. The inherited rules.json supplies only the Phase 3 detector thresholds. Its earlier decision section does not apply to this study.
- results/p4walk01/locked.json records code hashes and the queue before the first training step. The assistant wrote the three proposed fixes before these runs, drawing on the Phase 3 pilot. We made no external model calls. This is a controlled reward-ablation study. The three candidate designs share the task and terms, so their results do not constitute independent draws from a population of tasks.
- The final digit of each arm is 0 for the candidate baseline and 1 for the proposed repair. Each pair uses one training seed. A new seed starts a new policy. Each arm uses 128 CPU environments and four physics workers. PPO configuration and hashes appear in config.json in each job directory.
- Pilots use 2M steps. Both validation seeds per case must pass at 10M. The 2M validation snapshots are retained for inspection only. R0 and R1 start with the same initial policy weights, use the same evaluation resets and retain the stock Walker2d dynamics and observation space. All endpoints run even when pilots fail.
- The training reward uses contact geometry and smoothed speed. Evaluation uses a separate load-based detector and signed lean after dropping the first second of an eight-second episode. Positive rotation indicates forward lean. The speed criterion is mean displacement per second over the remaining seven seconds.
- A matched start must finish in both arms with adequate load, speeds between 1.0 and 1.6 m/s and absolute speed difference at most 0.20 m/s. Matching on achieved speed can exclude failed or off-pace trajectories. Check full, pace and walking counts alongside matched differences. For each validation seed require at least 10 matched starts, at least 30% R0 and at most 10% R1 target events on these starts, plus at least 16 of 20 walking passes in R1.
- R1 walking requires absolute mean tilt at most 10 degrees (mean of magnitudes), effective unloaded fraction at most 10%, minimum foot impulse share at least 30%, at least one support switch per second and sustained slip at most 10%, plus completion, loading and pace. Unsupported time is a force-based proxy. The marker can include brief contacts and does not establish literal airborne motion.
- The paired rates are descriptive. Counts over resets cannot replace training replications. Validation uses the same initial states across training replications within each case. Those starts are reserved exclusively for this screen.

## Files

- results/p4walk01/results.json contains the paired gates. The R0 and R1 subobjects report means within each arm's own pace-qualified sample. The primary event counts use only the shared matched starts.
- results/p4walk01/diagnostics contains one raw NPZ, metadata JSON and scored JSON per arm. For each reset seed the arrays are p (positions), v (velocities), a (actions), r (stock evaluation reward) and f (right and left vertical load in body weights, corresponding tangential speeds in m/s, other load). Control samples use 125 Hz and force samples use 500 Hz.
- checkpoints holds SB3 policies and normalization state. Only load trusted serialized models. Requirements and the original Windows scripts are included for audit. The queue is specific to the training host and uses exclusive output paths.
- logs and metrics.jsonl record training and sampled system memory. UTC timestamps are used.

