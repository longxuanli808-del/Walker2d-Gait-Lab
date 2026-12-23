# Walker2d · Two independent speed checks

## Locked evaluation

Use one training seed per case and two new evaluation panels. The Rapid panel begins at 60,010,000 and the Toe panel at 60,020,000. Use 20 sequential resets each, with paired initial states. Alternate slow-first and fast-first orders. Both orders begin and end at 1.30 m/s. Each of the four blocks lasts two seconds. The other commands are 1.10 and 1.50 m/s.

Score the full schedule with the previous independent evaluator. For a joint pass, each trial must walk validly, retain its own target repair, have speed MAE at most 0.15 m/s and fast minus slow speed at least 0.15 m/s. Twenty trials are scored per arm. Keep the prior threshold of 16 joint successes in a single arm, pending all preservation and integrity checks. No additional target symptoms affect eligibility. Do not select intermediate checkpoints or retry missed trials.

## Rapid short steps

Use seed 710002 and the Rapid-A endpoint for both continuations. Reevaluate the archived Rapid-Control checkpoint from the previous comparison after its 2M continuation. Train the variant for exactly 2M steps, with identical reset sequence starting at 59,010,000, optimizer state, normalization, learning rate 0.000075, CPU PPO, 128 environments, 50-step rollouts and the original short final rollout. Check matching initial parameter and first neutral rollout digests.

The variant adds a directional penalty on the trailing 25-action mean velocity, using raw displacement to match the 0.2 s scoring interval. Subtract twice the excess above 1.10 during slow commands, and twice the shortfall below 1.50 during fast commands. Use only positive differences. Apply it from the 25th action in each block. Do not bridge blocks or episodes. No extra charge applies at 1.30. The coefficient is exploratory. This tests the combined design and cannot separate directionality from strength.

## Persistent toe support

Freeze the previous Toe-Control endpoint, seed 840001, trained with unit input gain. Reuse the identical weights and statistics. Compare unit inference gain with twice the normalized command deviation from its neutral value. Keep the physical commands and scoring targets unchanged. Check matching actions and root positions during the initial neutral period. Record the first and second seconds of the speed changes as diagnostics only.

An earlier exploratory replay on previously examined starts suggested 18 joint passes in 20 trials. The new starts test whether that observation holds for this policy. All three frozen evaluations have zero training steps. Their rollout hashes identify the original training jobs. No additional PPO updates take place.

## Scope

Both checks use selected policies and fresh reset panels within one simulator. They cannot establish generality across training seeds. Eligible cases proceed separately to the locked comparison from their original repaired policies. The new inference gain and directional penalty are screening interventions only. They do not change the subsequent reward editor or the Flight comparison.
