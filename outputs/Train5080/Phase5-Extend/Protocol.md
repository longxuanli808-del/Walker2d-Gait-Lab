# Walker2d extended command tracking check

## Planned comparisons

Run the two rapid-step arms and the two persistent toe-support arms concurrently on CPU. Keep each selected training seed, the saved policy, the Adam state and both normalization statistics. Restart the simulator at fresh paired resets beginning at 63,010,000 for Rapid and 63,020,000 for Toe. Roll out 128 environments with 4 workers per job. Use learning rate 0.000075, 10 epochs and minibatches of 256. Each block of 2 million transitions comprises 312 rollouts of length 50 and one of length 25. Continue without resetting training at the first two block boundaries. Four continuations at 6 million transitions each give 24 million additional transitions.

* Rapid, seed 710002. Extend Rapid-Control from Focus and Rapid-Variant from Pair. Their previous 2 million transitions used common initial weights, matched first rollouts and distinct rewards. Retain those rewards throughout. The variant penalizes slow-command overshoot and fast-command undershoot with coefficient 2 on the trailing 25-action speed. Both use unit command gain.
* Toe, seed 840001. Both jobs extend the same Focus Toe-Control checkpoint with the same training code and unit gain. Tracking weight stays at 1.5. Compare unit gain with double the normalized deviation from the neutral command solely at inference. Verify matching weights, normalization statistics and neutral prefixes. These two fits duplicate one trajectory and count as one training seed.

## Measurements and decision

Use separate evaluator processes with frozen parameters at 2, 4 and 6 million additional transitions. Reuse the same 20 paired resets at all three observations for each direction, beginning at 62,010,000 for Rapid and 62,020,000 for Toe. Alternate slow-first and fast-first schedules across trials. Begin and end at 1.30 m/s, with 1.10 and 1.50 m/s in the middle. Each block lasts two seconds.

Use the first two measurements only for diagnostics. At the final endpoint a trial must pass gait checks, retain that direction's repair, have speed MAE at most 0.15 m/s and a fast-minus-slow response of at least 0.15 m/s. Require at least 16 of 20 joint successes in a single arm and verify paired starts, archived baseline and preservation checks. Rescore from the recorded telemetry. Do not combine successes across arms, select intermediate peaks, retry misses or use other symptoms to reject a trial.

Review each direction independently for the subsequent comparison from its original repaired policy. These pilots describe selected cases. The extra gain and directional penalty stay out of the subsequent reward editing comparison.
