# Walker2d | Phase 6 speed training only

This mechanism check has three CPU PPO continuations, each from the corresponding Phase 4 repaired model with Adam and normalization restored. The controls are the archived Phase 6 C fits listed in controls.json. All three use the fixed C edit (speed weight 1, motion cost 0) with a 500k target ramp. Match both initial weights and the first rollout including rewards. Require equal policy weights at each 2M checkpoint through the intervention boundary. Keep all outcomes. The run does not resample editors or compare history formats.

| Case | Source | Seed | Training change after the boundary | Inference gain reserved |
|---|---|---:|---|---:|
| Excessive flight | F1 | 830002 | After 2M, multiply the tracking error cost by 1.5 | 1 |
| Rapid short steps | R3 | 710002 | After 4M, penalize slow overshoot and fast undershoot over 25 actions with coefficient 2 | 1.25 |
| Persistent toe support | T1 | 840001 | After 2M, multiply the tracking error cost by 1.5 | 2 |

Train at unit gain for 10M new transitions per case, 128 environments, fixed original Phase 6 reset blocks, 50 actions per rollout (25 at each 2M boundary), 256 samples per minibatch, ten epochs and a learning rate of 0.000075. Carry continuous simulated states across training blocks. This transfers Phase 5 mechanisms into the Phase 6 budget and keeps the archived C comparison matched. The original Phase 5 pilots used different restart schedules and durations.

Stop after verifying the final model and normalization files. Save 2M checkpoints for auditing. No test starts, recurrence scoring, automatic retries, or Phase 7 launch. A completed fit alone does not establish task success. Future comparisons should keep evaluation gains equal between matched policies and report unit gain separately.
