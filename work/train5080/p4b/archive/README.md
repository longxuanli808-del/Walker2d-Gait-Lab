# Phase 4B | Walker2d repair screen

This archive covers the completed pairs of run p4b01. The report headline distinguishes a partial snapshot from the final screen. The two candidate rewards were designed using earlier Phase 4 observations. Their thresholds are exploratory, specific to this task, and carry no clinical interpretation. The experiment asks whether two proposed fixes hold across independent training seeds. It does not test recurrence after a later reward edit.

## Reproduce the counts

Extract the archive and run `python3 -B verify.py .` in its top directory with Python 3.10 or newer. On Windows use `python -B verify.py .`. The checker reconstructs each scored episode from numerical arrays using the Python standard library, verifies the paired counts and reports incomplete bundles separately. It never deserializes the saved models. Use SHA256SUMS to check individual file hashes.

## Read the report and CSV files

- Phase4B-Report.html presents the decision and the paired data for each completed training seed. The arrows run from baseline R0 to proposed repair R1.
- Phase4B-Pairs.csv records both the arm-specific and matched statistics. Fields containing `matched_` use only the common eligible starts at comparable speed. Each arm's other means use its own pace-qualified starts. The `events_with_lost_support` and `events_within_support_limit` counts partition the matched events by the inherited 10% unsupported-time limit. This overlap is descriptive and does not influence qualification.
- Phase4B-Episodes.csv contains all evaluation outcomes, including early terminations, one row per policy and reset. An empty endpoint on an incomplete trial means the trial cannot be scored. Walking counts retain all 20 resets. A failed walk cannot qualify as a successful repair.
- Phase4B-Compute.csv records the training seed, initial weights hash, throughput, elapsed training time and sampled memory per policy. Parallel policy durations overlap. The report shows wall time from launch through the last scored pair.
- Repair-Histories.md lists the candidate-specific changes, evidence and accompanying changes in gait.

## Design and measurement

Both arms target 1.30 m/s. Each pair starts with identical policy parameters and uses the same reset states. The queue includes two pilot pairs at 2 million steps per policy and four validation pairs at 10 million steps per policy. The full plan totals 88 million environment steps, 12 independently trained policies and 240 scored episodes. A single pair runs 128 parallel environments per arm with four CPU physics workers each.

A full episode lasts 8 seconds. After the first second, the main observation window lasts 7 seconds. Ground force is measured at 500 Hz. Angles and displacement use the 125 Hz control grid.

- Rapid support switching occurs above 5 switches/s. This corresponds to at least 36 qualifying changes of support during 7 seconds. A foot must reach at least 5% of body weight for at least 8 ms to count as supporting. Count changes of side between exclusive support periods lasting at least 20 ms. This is an indirect measure of rapid stepping. Stride length is not inferred.
- High peak foot load occurs above 4 body weights (BW). Sum both feet's normal forces at each sample. Average every contiguous block of 10 samples and record the maximum across all 3,491 windows. The peak can occur anywhere during stance. Training uses a separate three-tick estimate.

Each match requires both policies to complete the episode, carry adequate load, move at 1.0–1.6 m/s and differ in speed by at most 0.20 m/s. For each validation training seed require at least 10 matched starts out of 20, at least 30% target events in R0, at most 10% in R1, and at least 16 R1 walking passes out of all 20. Both validation seeds must pass. Pilots do not determine qualification. Matching by observed speed can exclude poor outcomes, so consult the full episode data alongside the matched counts.

The inherited walking screen checks completion, adequate loading, pace, tilt magnitude, unsupported time, impulse balance, minimum switching rate and sustained slip. A walking pass can coexist with either new event. Each candidate is judged against its own assigned target. Both comparisons share the simulator and core task. Validation seeds within each candidate share the same evaluation resets. Repeated resets describe policy variability and cannot establish additional independent training replications.

## Evidence and implementation

- training/p4b01/study.json describes the design. protocol.py specifies the decisions. The copied rules.json supplies the inherited detector thresholds only. results/p4b01/locked.json records the planned training order and file hashes before training.
- results/p4b01/results.json contains paired summaries. diagnostics includes raw NPZ files, metadata and per-episode scores. Arrays indexed by reset seed use p for positions, v for velocities, a for actions, r for stock evaluation rewards and f for the two normal foot loads, two tangential speeds and other load.
- Per-run metrics.jsonl files store training telemetry. The live viewer uses separate preview files excluded from this archive. Preview actions and curves play no role in the evaluation counts.
- checkpoints contains serialized SB3 models and normalization state. Only load trusted models. The included queue is specific to the original Windows host. UTC timestamps are used throughout the numerical records.

