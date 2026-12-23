# Walker2d · Phase 6 speed response audit

**Every new trial passed the basic walking check, retained the target repair and met the mean absolute error limit. All 60 missed the speed gap.** The slow-cue intervention improved the gap on all 20 matched starts. The toe intervention eliminated the five observed early falls.

## What was tested

These are three fixed-seed development runs of 10 million additional transitions each. The two earlier continuous policies serve as archived controls. We reused the same 20 initial states and command orders within each direction. The 60 new evaluations represent three trained policies on two sets of 20 starts. They do not establish performance across training seeds.

| Branch | Phase 4 source | PPO seed | Change from its continuous control | Evaluation gain |
|---|---|---:|---|---:|
| Rapid-Slow | R3 | 710002 | After 4M, increase the penalty coefficient for walking too fast during the slow cue from 2 to 3. Keep the fast-cue coefficient at 2. | 1.25× |
| Rapid-Switch | R3 | 710002 | After 4M, increase the same directional error coefficient from 2 to 3 only during the first second of each slow or fast cue. | 1.25× |
| Toe-Start | T1 | 840001 | After 2M, skip the extra 0.5× tracking penalty during the first two seconds of each episode. Keep the original tracking and heel terms throughout. | 2× |

Both rapid branches independently continued R3. Neither used the other branch as input. The rapid penalty first requires 25 actions under the same cue, so the stronger switch penalty applies to actions 25–125 of each non-neutral block. Toe-Start did not add a fast-cue penalty. The saved checkpoints matched their controls through 4M for Rapid and 2M for Toe. All three training logs record nonzero penalties.

**Common training settings.** Walker2d-v5, CPU PPO, 128 environments, learning rate 0.000075, minibatch size 256 and ten epochs per update. Each 2M block used 312 rollouts of 50 steps and one rollout of 25 steps per environment. Each fit completed 1,565 updates. The policy, Adam state and normalization were inherited. Each policy trained continuously with checkpoints every 2M. The reference ramped from 1.30 m/s to the commanded speeds over the first 500,000 transitions. Training used unit input gain. Evaluation scaled the normalized speed command around 1.30 m/s without changing physical targets. No new history comparison was performed in these three runs.

## How an evaluation passes

Each frozen policy received ten slow-first and ten fast-first trials. The four two-second blocks were neutral, slow, fast, neutral or neutral, fast, slow, neutral. Neutral was 1.30 m/s, slow 1.10 and fast 1.50. The first second was excluded from speed scoring.

1. Complete the eight-second trial and pass the basic walking checks, including balance, alternating steps and clearance.
2. Avoid the target symptom. Rapid requires both a step rate above 5 Hz and a foot placement distance below 0.30 m to flag a fault. Toe flags a fault if either foot fails to lower its heel to within 2 cm of the ground in at least 80% of measured stances. Other symptoms are recorded separately.
3. Keep mean absolute speed error at or below 0.150 m/s over 35 non-overlapping 0.2 s windows.
4. Average at least 0.150 m/s faster during the fast cue than during the slow cue within that same trial.

The model needs at least 16 joint successes out of 20, complete target measurements on at least 16 valid walks and a target fault rate no higher than 10% of valid walks. A constant 1.30 m/s would produce a mean absolute error of 0.114 m/s over the seven scored seconds but a speed gap of zero. The two speed checks measure different behaviors.

## Measured outcomes

Speeds and errors use m/s. Means include only valid walks.

| Policy | Walks | Target faults | Mean error | Slow | Fast | Mean gap | Best gap | Joint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rapid control | 20/20 | 0/20 | 0.1159 | 1.3406 | 1.4258 | 0.0852 | 0.1057 | 0/20 |
| Rapid-Slow | 20/20 | 0/20 | 0.1102 | 1.3186 | 1.4388 | 0.1201 | 0.1462 | 0/20 |
| Rapid-Switch | 20/20 | 0/20 | 0.1297 | 1.3708 | 1.4403 | 0.0695 | 0.1041 | 0/20 |
| Toe control | 15/20 | 0/15 | 0.1027 | 1.1919 | 1.3139 | 0.1220 | 0.1310 | 0/20 |
| Toe-Start | 20/20 | 0/20 | 0.1195 | 1.1989 | 1.2868 | 0.0879 | 0.0957 | 0/20 |

**Rapid-Slow.** The gap improved on 20 of 20 matched starts by a mean of 0.0349 m/s. The best trial missed the cutoff by 0.0038 m/s. The 16th highest gap was only 0.1053 m/s. Slow-cue walking remained 0.2186 m/s above target on average.

**Rapid-Switch.** Only five matched starts improved. The slow-cue speed rose on all 20 starts, offsetting the small increase in fast-cue speed.

**Toe-Start.** All five starts that previously ended before the first command change now completed. On the 15 starts with valid walking in both policies, all 15 speed gaps decreased by a mean of 0.0341 m/s. The fast-cue speed was 0.2132 m/s below target. The short-step detector flagged all 20 new toe trials and all 15 valid control trials. This secondary observation did not affect the toe result.

## Limits and interpretation

The archived Phase 5 staged policies achieved 17/20 for Rapid and 20/20 for Toe at the same additional 10M budget, gains and starts. The current runs used the Phase 4 repairs and continuous training. They did not inherit the successful Phase 5 weights. The restart schedule and sampled trajectories differ, so this comparison cannot isolate a cause.

The speed target changes with the command, while some inherited gait terms still scale with speed up to a fixed 1.30 m/s. At 1.10 m/s the multiplier is 0.846. This could discourage slowing down. Its causal effect was not tested. The three interventions did not directly optimize the measured difference between the two block averages.

**Verification.** The audit checked the source manifest and the three score files against the stored verification hashes, matched starting states and command orders to the archived controls, recomputed fast-minus-slow differences from block speeds, and checked the joint decision for every new trial.

[Paired trial data, 60 new and 40 control rows](Rapid-Toe-Trials.csv) · [Matched historical checks](../Phase6-Review/Summary.md)
