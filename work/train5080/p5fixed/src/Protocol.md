# Walker2d Phase 5 | Fixed-case speed preflight

This run checks whether the existing repairs are retained when speed is visible and whether a prespecified speed cost permits command following. Each case uses one selected training seed. Initial states are repeated measurements of that policy. Conclusions apply only to the selected cases.

## Fixed runs

| Case | Seed | Training start | Steps per fit | Learning rate | Original reward |
|---|---:|---|---:|---:|---|
| Rapid short steps | 710002 | Original shared 8M source | 4M | 0.000075 | R3, cadence3 |
| Persistent toe support | 840001 | Archived step 0 | 8M | 0.0003 | T1, heel1 |
| Excessive unsupported time | 830002 | Archived step 0 | 8M | 0.0003 | F1, flight1, support ramps over 2M |

1. Recheck the archived 17-input control and repair at 20 new paired starts using the locked gait and matched repair rules. These models receive no speed instructions.
2. **Preserve** reproduces the selected repair training procedure with the original reward and an eighteenth observation containing the command.
3. **Respond** starts from the same weights as Preserve, including the same stochastic state at sampling. Its only change is a fixed development cost of 4 times the absolute error between smoothed speed and command. The coefficient uses the upper bound of the existing adapter as a sensitivity probe. The action-change weight is zero. There is no language-model call.

The two new fits per case are parallel controls, never sequential updates from each other's results. The six fits total 40M new environment steps. Only endpoints count. Save 2M checkpoints. Retain failed trials and partial records.

PPO uses CPU, 128 environments, 50 actions per rollout (25 at each 2M boundary), minibatches of 256, ten epochs and no KL cut-off. Reload Toe and Flight at 2M with model, Adam and normalization intact, restarting episodes as in the original procedure. Rapid carries the original source optimizer and normalization. Preserve the original 17 features, zero-initialize the new weight and Adam columns, and use a 1.30 mean and 0.02 variance prior for the Rapid speed feature. Toe and Flight start with fresh statistics. Both conditions use identical symmetry and command handling. Check policy and value equivalence on expansion. Verify matched initial weights and first pre-update trajectories across conditions.

## Measurement plan

Each episode lasts at most eight seconds. Two-second blocks use 1.30, 1.10, 1.50, 1.30 m/s on even-indexed trials. Reverse the middle two on odd trials. Record raw positions at 125 Hz and force traces at 500 Hz. Score the 35 non-overlapping 0.2 s windows after the first second, including transitions. A trial follows commands if mean absolute speed error is at most 0.15 m/s and high minus low mean velocity is at least 0.15 m/s. Each case uses 20 starts per panel, beginning at 51,000,000 plus 10,000 times the one-based case index for the archive recheck. Use 52,000,000 and 53,000,000 respectively as bases for Preserve and Respond. Both panels are preflight data. Do not compare them as paired trial outcomes. Reserve 54,000,000 onward for untouched later tests.

* Preserve needs at least 16 valid walks, no unmeasurable target on a valid walk and the original event on at most 10% of valid walks.
* Respond needs at least 16 of all 20 trials to pass gait, avoid the original event and meet both speed criteria in the same trial. This is a pilot decision rule. A failure of this single coefficient cannot establish that the task is impossible.
* The three targets are separate. Other symptoms are reported descriptively. The flight screen distinguishes the 20% gait ceiling from the 10% unsupported-time event threshold.
* Eligibility for independent review requires the archive recheck, initialization parity and both pilot checks for that case. A numerical pass still requires anonymous paired visual and contact review before formal promotion. A later revision must keep its original failure and be labeled as a follow-up. Do not change already evaluated cases.

Stop after Phase 5. No automatic editor calls, Phase 6 fits, or Phase 7 recurrence conclusions.
