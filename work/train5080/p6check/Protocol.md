# Phase 6 speed mechanism check

Freeze the 10M endpoint from each revised fit and the corresponding archived C endpoint. Compare within each case using twenty new paired starts, with ten slow-first schedules and ten fast-first schedules. Each case retains one fixed training seed. The 200 rollouts include repeated inference modes and archived controls. There are 20 distinct start conditions per case.

Use the Phase 5 inference settings as the primary check for both policies. Use gain 1.25 for Rapid, 2 for Toe and 1 for Flight. Report a second unit-gain diagnostic for Rapid and Toe. Gain affects only the normalized command deviation from 1.30 m/s. Scoring uses the original physical targets at all times. Keep paired neutral-action prefixes and identical initial-state digests across gains.

Use the archived per-case gait and speed scorer. Require valid walking, absence of the target fault, speed MAE at most 0.15 m/s and fast-minus-slow response at least 0.15 m/s in the same trial. At least 16 of 20 trials must qualify, with at least 16 valid walks, all valid walks measurable and target fault rate no higher than 10% of valid walks. Other symptoms remain descriptive. Verify hashes, freeze normalization and weights, retain trajectories and rescore them. No fitting, formal history comparison, or downstream job launch.
