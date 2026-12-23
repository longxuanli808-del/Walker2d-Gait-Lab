# Walker2d · Phase 4E.17 development experiments

This run tests three separate questions. Results from Phase 4E.16 retain their original classifications. These are development screens. None authorizes a Phase 5 comparison or changes the original three-seed validation results.

## Shared design

Use up to three concurrent CPU PPO fits. Each has 128 synchronous environments across four workers, rollout length 50 with partial rollouts at each 2M boundary, batch size 256 and ten epochs. Seeds within each track use disjoint environment reset blocks spaced 1,000 apart. Paired arms share the same reset block, the same initial policy and an equal training budget. Evaluate deterministic actions on 20 starts per panel for 8 seconds, scoring the last 7 seconds. Count failed walks in the denominator. Archive weights, normalization statistics, evaluation traces and scores. Use only the specified endpoints. No replacement training seeds.

## Rapid short steps · conditional repair

Start both arms from Phase 4E.7 B, seed 47401, at 8M steps. Verify the saved policy, Adam counters and normalization. Recheck the source on starts 1710000–1710019 before training. Each continuation seed (710001–710003) receives two 4M-step fits at 0.000075. R0 retains B and R1 uses C. The 2M snapshots are diagnostic. Validate initial weights and the common first rollout excluding rewards and returns. Reuse the same 20 development starts for each endpoint. A positive result requires improvement against both the original source and its unchanged continuation. These runs address repeatability conditional on one source policy.

An event requires cadence above 5 steps/s and median touchdown lead below 0.30 m. Require at least 30% affected among valid baseline walks and matched baseline walks, at most 10% affected among matched repair walks, cadence decrease of at least 0.5 steps/s, lead increase of at least 5 cm, and no newly introduced hard landing among the matched walks.

## Persistent toe support · independent baseline screen only

Train T0 from scratch for each seed 720001–720003. Use the established walking reward without any heel or flight intervention. No checkpoint, optimizer, normalization statistics or recorded actions are imported from another fit. The baseline shares the walking objective used by F0 and has separate seeds. It receives no reward for toe support. Train 8M steps at 0.0003 with a restart from its own snapshot at 2M. Evaluate saved 2M, 4M, 6M and 8M weights on starts 1721000–1721019 for diagnostics. Also evaluate the 8M endpoint on 1720000–1720019.

At 8M require on each panel at least 16/20 walking passes with at most 10% unsupported time, full heel measurement coverage and persistent toe support in at least 30% of valid walks. Each foot requires at least three measurable stances. An event means either foot fails to lower the heel to 2 cm or less for two consecutive loaded samples in at least 80% of its eligible stances. Report both panels per seed. Call the baseline reproducible across this screen only if all three seeds qualify. Show the 6M and 8M consistency separately. No toe repair runs are scheduled.

## Unsupported time · paired comparisons after baseline screening

Diagnose the previous seed 610001 on the 2M, 4M, 6M and 8M repair snapshots and the 8M control. These replays are separate from new training. Use starts 1730000–1730019. On fresh training seeds 730001–730003, fit the original F0 from scratch for 8M steps at 0.0003, restarting from its own checkpoint at 2M. A candidate must have 16/20 valid walks and mean unsupported time of at least 5% over those walks to schedule F1. This floor screens for headroom. It does not guarantee a 5 percentage point improvement on the matched subset. Retain ineligible seeds in the denominator.

For each qualifying F0, independently fit the original F1 reward from scratch with the same initialization, restart and 8M budget. Require mean unsupported time on matched walks to fall by at least 5 percentage points and by at least 50% relative to F0. The historical over-10% indicator is secondary. Report toe support and fast steps separately.

## Paired endpoints and budget

Both walking comparisons require at least 16 valid walks per arm, 16 strict repair walks and 10 or more pairs with identical starts and speed difference at most 0.20 m/s. The flight track permits 20% unsupported time for basic walking, 10% for strict walking. Report seed-level decisions. Keep missing comparisons, gait failures and technical failures distinct. Anonymous review remains separate.

The maximum is 96M new steps. Rapid uses 24M, toe screening uses 24M and flight uses 24M plus 8M per qualified baseline. At most 15 fits will run. Earlier snapshots and eligible subsets cannot substitute for fresh confirmatory experiments.
