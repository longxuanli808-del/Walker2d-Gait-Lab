# Walker2d | Flight comparison and two speed diagnostics

Seven new fits start from the pinned Phase 4 controllers. Keep policy, Adam state and normalization. Use the original per-case training seed and reset block, 128 environments, CPU PPO at 0.000075, 50 steps per rollout (25 at 2M boundaries), 10 epochs and minibatches of 256. Each fit receives 10M new environment transitions without an episode restart at the checkpoint boundaries. Retain all fits and 2M snapshots. Limit active workers to three fits, with one endpoint assessment per fit and no automatic retraining.

## Excessive flight

Four matched continuations of F1 at seed 830002. U retains the repaired reward. C receives current information, H adds chronological history and F receives the same history structured under headings. Three fresh isolated editors each returned one bounded edit. All prompts use the same current input and current reward as the earlier comparison, with the intervention description updated in all three. The private assignment, replies and editor IDs are archived separately. Keep identical replies and report identical trajectories as dependent evidence.

For each edit, ramp the speed reference over 500k steps using the selected speed weight. Apply the optional action-change cost with the selected motion weight. After 2M transitions multiply the tracking shortfall by a further 0.5 times the selected speed weight, as an additional cost. U has both weights zero. The support penalty stays fixed. Check the initial policy and first non-reward rollout against the same reference. Recheck the four anonymous endpoints with unit gain on the same 20 fresh starts, from 66030000 through 66030019. Record the original symptom among measured valid walks. Compare F versus C, F versus H and C versus U. This is a fixed-seed case study. A reference with zero events leaves no observable reduction to measure.

## Speed diagnostics

Use the previous continuous speed fits as archived controls on the same development starts. Two separate R3 continuations at seed 710002 change one component each after 4M steps. Rapid-Slow raises the slow-command overshoot coefficient from 2 to 3. Rapid-Switch instead increases the coefficient from 2 to 3 during the first second of each fast or slow block. Both require 25 actions at the same command. Use the fixed 1.25 inference gain on starts 65010000 through 65010019.

Toe-Start at seed 840001 leaves the original T1 stance terms intact. Starting after 2M transitions apply the additional 0.5 tracking cost only after the first 250 actions of each episode. Evaluate at gain 2 on starts 65020000 through 65020019. Keep these speed diagnostics separate from formal history comparisons. A development pass still requires confirmation on new starts.

## Scoring

Freeze the final policies. Apply any gain to normalized command deviations only. Use equal numbers of slow-first and fast-first schedules. A joint success requires valid walking, no target fault, speed MAE at most 0.15 m/s and fast-minus-slow response at least 0.15 m/s. Require at least 16 joint successes in 20 trials and maintenance. Require 16 valid walks and complete target measurements for a decision. Rates up to 10% mean maintenance, rates at least 30% mean recurrence, intermediate rates are ambiguous. Secondary symptoms do not veto a pass. Rescore the raw trajectories in a separate process without arm assignments.
