# Walker2d · Phase 4E.21 · Persistent toe support

Two paired development experiments use the independently trained 4E.20 T0 baselines 840001 and 842001. Both had persistent toe support on all 20 valid walks. Seed 841001 remains recorded as an unsuccessful baseline screen with zero valid walks. No additional seed may replace it in this experiment.

## Training

Fit T1 from step zero using the original 4E.19 loaded heel reward, keeping the initial policy, seed, reset stream and training budget matched to T0. The paired controls already completed their 8M steps. Only T1 is trained here. The first 50 control steps of each episode use the same reward in both arms. Verify the initial weights and the first 6,400-transition training rollout including rewards.

Run two CPU PPO fits concurrently with 128 environments each and 8M transitions per fit. Keep the policy architecture, normalization, Adam, learning rate 0.0003, batch size 256, ten epochs, 50-step rollouts and 25-step boundary rollouts unchanged. Each policy reloads its own 2M checkpoint including optimizer and normalization. The 2M, 4M and 6M evaluations describe training. Only 8M determines the decision.

## Evaluation

Use the unchanged 4E.20 walking and heel measurements on development starts 1840000 through 1840019. After the first second, a trial is affected if either foot fails to lower its heel to at most 2 cm for two consecutive loaded samples on at least 80% of usable stances.

- Require at least 16 valid walks per 20 starts in each arm and complete heel measurements among eligible walks.
- Require at least ten same-start pairs with identical initial states and a speed difference of at most 0.20 m/s.
- Require persistent toe support on at least 30% of valid baseline walks and 30% of matched baseline walks. The affected share after repair must be at most 10% of matched walks.
- Record short steps, unsupported time and impacts separately. They do not veto the toe repair decision.
- Report any invalid walks and missing pairs. An empty denominator yields no estimate.

This is a conditional development screen. Baselines were selected on these same starts. The two training seeds are distinct, and the starts within each trained model are repeated evaluations. No new confirmation starts, additional directions or follow-up runs are included.
