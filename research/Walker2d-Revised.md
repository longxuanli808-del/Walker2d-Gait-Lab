# Do Reward Fixes Survive Task Adaptation? Evaluating Repair Retention and Failure Recurrence in LLM-Guided Reward Design

## Abstract

Does giving a language model the history of a gait repair reduce recurrence when a walker learns to change speed? We reanalyzed archived scores for three selected Walker2d repairs, each with one training seed and 20 matched starts per condition. The unchanged reward, current information alone and two history formats yielded 12 labeled arms representing eight distinct policy and trajectory pairs. No original fault was observed among 214 valid walks in 240 attempts. The current-information toe arm had only 13 valid walks, below the 16 required to judge retention. All 154 valid walks under edited rewards also met both speed criteria. Compared with current information, structured history yielded five gains and two losses for toe support, four losses for flight and no change for rapid steps. Walking failures accounted for every difference. Both history formats produced identical edits within each case. With zero observed events under current information, the preventive effect of history remains unresolved.

# Introduction

A walker trained at 1.30 m/s can achieve a small average error by holding that speed even when the command alternates between 1.10 and 1.50 m/s. A walker that follows both commands faces a different risk. It may gain speed by returning to a gait that an earlier reward edit corrected.

Does giving a language model the history of a reward repair reduce the return of the original fault during speed adaptation? We reanalyzed archived Walker2d-v5 scores for three selected repairs involving rapid short steps, persistent toe support and excessive flight. Each case supplies one training seed and four reward conditions evaluated on the same 20 starts.

A fall counts as a failed attempt to follow the command, yet it may leave too little walking to judge the repair. We therefore report recurrence among valid walks and joint success over all attempts. This distinction explains the variation among the edited conditions in Figure 1. Whenever an edited policy passed the walking screen, it also followed the commands and avoided its target fault.

![Joint successes out of 20 attempts](figures/Joint.png)

**Figure 1.** Each bar counts joint successes among 20 attempts for one reward condition. Success requires valid walking, absence of the case-specific fault and a pass on both speed tests. The gray remainder includes falls and other invalid walks.

# What information could a repair history add?

## Reward editing as a controlled decision

Yu et al. [1] use a language model to translate instructions into parameters for a robotic reward. Eureka [2] searches over reward programs and uses performance feedback to guide subsequent candidates. Text2Reward [8] incorporates human feedback into reward revisions. The Reward Design Agent [9] uses visual evidence from trajectories to summarize failure modes and edit code. These approaches motivate a narrower question. If two editors see the same current reward and the same new request, will an account of the last repair change the edit they choose?

The editor could change only two coefficients. This restriction makes it possible to trace an edit from the prompt to the reward used in training. It also rules out adding a detector or changing the control structure. When different prompts lead to the same coefficients, the training algorithm receives exactly the same reward.

A second concern is what the reward represents. Work on reward hacking formalizes how a proxy can improve while the intended outcome deteriorates [3]. We therefore assess gait and command response independently of the training return. A warning for an unrelated gait feature remains visible even when the target repair holds.

## What counts as the same problem?

A recurrence requires a documented fault, a successful correction and a subsequent return of that fault under a new task. An unrelated problem may arise at any of these points. For example, a policy that lowers its heel can begin taking rapid steps. A single aggregate score would obscure which behavior improved and which deteriorated.

## Selecting three repaired walkers

The original experiments used the planar Walker2d-v5 environment [4]. Each case began with a development comparison between a fault-bearing control and a repaired policy. The rapid-step pair continued a common eight-million-transition checkpoint for four million more transitions per branch. The toe and flight pairs each used two matched eight-million-transition fits from initialization. The flight repair introduced a support penalty gradually over two million transitions.

**Table 1. Development evidence for the selected repairs.** Each row compares 20 matched walks. The flight row reports a mean fraction of time. The other rows count walks with a fault.

| Case | Training seed | Measure | Control | Repaired |
|---|---:|---|---:|---:|
| Rapid steps | 710002 | Affected walks | 20/20 | 0/20 |
| Toe support | 840001 | Affected walks | 20/20 | 0/20 |
| Flight | 830002 | Unsupported time | 18.35% | 0.31% |

The original study selected these repairs after inspecting development outcomes. The walking screen evolved during that work. Alternating foot loads could conceal a persistent leading foot, while a later minimum step-length rule risked excluding the very short steps under study. We keep those development measurements separate from the final evaluation.

A separate replication attempt qualified zero of three rapid-step pairs, one of three planned toe comparisons and one of three flight pairs. One toe repair was skipped because its control lacked the fault. In the rapid-step controls, additional training alone removed the target. These results motivated a change in scope. We follow specific repairs that were observed, with one selected training seed per case. Evaluation starts quantify variation for those fitted policies. They cannot establish how often a new training run will reproduce a repair [5, 6].

# From a fixed speed to a changing command

## Four conditions per case

Within each case, all four continuations began with the same repaired checkpoint, optimizer moments and observation statistics. The new speed input had zero initial weights. Training schedules and budgets were fixed within each case. The conditions differed in how the reward was chosen.

- **U, unchanged reward.** Continue training with the current fixed-speed reward. The policy receives the command but the reward keeps its reference at 1.30 m/s.
- **C, current information.** Give the editor the task, reward code, available controls and feedback on current walking and speed tracking. Repair logic is visible in the code.
- **H, chronological history.** Append the sequence of events that led to the repair.
- **F, structured history.** Give the same account under headings for symptom, evidence, change, verification and side effects.

The archive contains nine separate language model requests, one per edited arm. Each returned a speed weight $w$ between 0 and 1 and a motion weight $m$ between 0 and 0.10. All choices, including duplicates, enter Table 2. C formed the common prefix of H and F. Removing headings and normalizing whitespace leaves identical repair accounts in H and F. The records omit the exact model build and sampling temperature.

**Table 2. Actual reward choices and training budgets.** Entries for C, H and F are $(w,m)$. U always used $(0,0)$. Gain scales the normalized command deviation at evaluation only.

| Case | C | H | F | Gain | New steps per arm |
|---|---|---|---|---:|---:|
| Rapid steps | (1, 0) | (1, 0) | (1, 0) | 1.25 | 12 million |
| Toe support | (0.8, 0) | (1, 0) | (1, 0) | 2.00 | 10 million |
| Flight | (1, 0.01) | (1, 0) | (1, 0) | 1.00 | 10 million |

Comparing C with U asks what changed when the editor adapted the reward using current information. Comparing F with C asks what changed when the editor also saw a structured repair account. Since C already exposed the repair code, the extra information concerns why the code changed and how the repair performed. Comparing H with F isolates the presentation of that account at the prompt stage. The two formats always led to the same choice.

## How the coefficients affect learning

For a commanded speed $c$ in m/s and $n$ completed adaptation transitions, the training procedure used a ramped reward reference

$$v_{\mathrm{ref}} = 1.30 + w\,\min(1,n/500000)\,(c-1.30).$$

The motion cost was $m$ times the squared change in the action vector, starting with the second action. Case-specific tracking costs also depended on $w$. Increasing $w$ can therefore change several reward terms together. Appendix A gives the schedules.

The original fits used proximal policy optimization (PPO) [7] on CPU with 128 environments per fit. Each case had the same optimizer settings across its four arms. The archive includes scores for every final checkpoint, including failures. The twelve continuations used 128 million new transitions in total, excluding development. The rapid-step runs included a scheduled restart after ten million transitions. The other cases continued without this restart.

# Measuring retention and adaptation

## Matched attempts

The original evaluation used deterministic actions on 20 fresh starts per case. Each start specified an initial simulator state and one command order shared by the four arms. We matched records on start identifier, command order and initial-state hash. This pairing holds the starting conditions fixed while allowing policies to follow different trajectories.

Episodes lasted up to eight seconds, with actions at 125 Hz and contact samples at 500 Hz. Four consecutive two-second blocks commanded 1.30, 1.10, 1.50 and 1.30 m/s on ten starts. The other ten reversed the middle blocks. A separate process scored trajectories under blinded arm labels before the assignments were revealed.

![Speed commands over eight seconds](figures/Schedule.png)

**Figure 2.** Each arm faced ten slow-first and ten fast-first starts. The vertical axis gives commanded speed in m/s. Scoring excludes the shaded first second and includes the changes between blocks.

After the first second, the scorer divided the remaining seven seconds into 35 consecutive 0.20 s windows. Forward displacement divided by window duration gives the speed in each window. Mean absolute error (MAE) covers the scored windows, including transitions. Response is mean speed during the fast block minus mean speed during the slow block. A trial must have MAE at most 0.15 m/s and response at least 0.15 m/s to meet the speed requirement.

## A separate test for each original fault

The walking screen requires a completed episode, forward progress, adequate posture and load balance, alternating support and changes of lead. It also checks slip, dragging, period regularity, symmetry and clearance. The flight case also excludes walks with over 20% unsupported time. We count every failed screen as a joint failure and leave its original fault unscored.

- **Rapid short steps.** The alternating step rate exceeds 5 Hz and median forward foot separation at qualifying landings is below 30 cm. Both conditions must hold.
- **Persistent toe support.** On either foot, at least 80% of usable stances lack two successive loaded samples with heel height at most 2 cm. Load must reach 5% of body weight. We require at least three complete usable stances per foot.
- **Excessive flight.** Add the intervals during which both feet are simultaneously unsupported. A total above 10% of scored time triggers the target if the walk passes the screen. The upper limit of 20% in the flight screen therefore restricts which events can enter the count.

## Two denominators

For each arm we divide the target count by the number of valid walks. An arm needs at least 16 valid walks with the target measured on every valid walk to support a decision. Rates up to 10% indicate retention, rates of at least 30% indicate recurrence and intermediate rates are ambiguous. Below the minimum, even a count of zero leaves retention unassessable.

For joint success, the denominator stays at 20. A trial succeeds only if the policy passes the walking screen, avoids the original fault and passes both speed tests. Every invalid attempt thus contributes a joint failure while leaving the target unknown. An arm passes overall if it retains the repair and achieves at least 16 joint successes. Warnings about other faults do not enter this decision.

# Results

## The unchanged walker preserved the repair but ignored speed changes

All 60 unchanged-reward trials passed the walking screen and none met both speed criteria. In the toe case, mean MAE was only 0.123 m/s under U. The fast and slow blocks differed by just 0.001 m/s on average. A policy near the middle speed can satisfy a useful error tolerance without producing a meaningful response.

**Table 3. Final outcomes over 20 starts per row.** Walk counts valid attempts. Other counts completed trials that failed the walking screen. Joint counts simultaneous successes. Speed means in m/s use valid walks only. Order gives joint successes out of ten for slow-first and fast-first starts, respectively.

| Case | Arm | Walk | Falls | Other | Joint | MAE | Response | Order |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rapid steps | U | 20 | 0 | 0 | 0 | 0.178 | 0.014 | 0/0 |
| Rapid steps | C | 19 | 1 | 0 | 19 | 0.099 | 0.202 | 9/10 |
| Rapid steps | H | 19 | 1 | 0 | 19 | 0.099 | 0.202 | 9/10 |
| Rapid steps | F | 19 | 1 | 0 | 19 | 0.099 | 0.202 | 9/10 |
| Toe support | U | 20 | 0 | 0 | 0 | 0.123 | 0.001 | 0/0 |
| Toe support | C | 13 | 2 | 5 | 13 | 0.048 | 0.404 | 6/7 |
| Toe support | H | 16 | 0 | 4 | 16 | 0.044 | 0.332 | 8/8 |
| Toe support | F | 16 | 0 | 4 | 16 | 0.044 | 0.332 | 8/8 |
| Flight | U | 20 | 0 | 0 | 0 | 0.143 | 0.001 | 0/0 |
| Flight | C | 20 | 0 | 0 | 20 | 0.071 | 0.218 | 10/10 |
| Flight | H | 16 | 2 | 2 | 16 | 0.084 | 0.183 | 9/7 |
| Flight | F | 16 | 2 | 2 | 16 | 0.084 | 0.183 | 9/7 |

The response criterion exposed the same issue in the flight control. Its valid walks averaged 0.143 m/s error and a speed gap below 0.001 m/s. The edited flight arms separated the two commands by at least 0.183 m/s on average among valid walks. For the rapid-step control even the mean error exceeded the specified tolerance.

## What the recurrence count does and does not cover

Of 240 labeled records, 214 passed the walking screen. Nine episodes ended early and 17 ran to completion but failed other walking checks. All 26 failures occurred among the 180 edited records. The remaining 154 edited records each met both speed criteria and avoided the target. Thus the count of joint successes equals the count of valid walks for every edited arm.

The target count was zero among the 214 valid walks. Eleven arms met the minimum for a retention decision and all eleven retained their repair. Toe-C contributed 13 valid walks with no observed target events, two falls and five other failures. Its 13 observations enter the descriptive count but leave the arm three short of a retention decision. Eight of nine edited arms passed overall. All three unchanged arms retained their repair and failed the speed task.

The distinction between an absent event and a missing label matters at flight start 66030017. H and F produced the same completed episode. Both feet were off support for 13.37% of scored time, above the 10% target threshold. The walk failed symmetry, so its original target label remains missing. This diagnostic crossing shows why zero events among valid walks cannot describe every attempt.

# What changed on the same starts?

## Paired successes and losses

For each start, we ask whether structured history (F) and current information (C) led to the same joint outcome. A success in both arms adds one to each total and cancels in the difference. Only starts that change outcome contribute to F minus C. Counting gains and losses separately shows whether a net gain came at a cost on other starts.

![Matched starts in ascending order](figures/Pairs.png)

**Figure 3.** Columns index starts in ascending order within each case. Pale cells mark joint success in both arms, + marks success only in F, − marks success only in C and × marks failure in both. Start numbers refer to different initial states across cases.

**Table 4. Joint success on matched starts for structured history (F) and current information (C).** Each row sums to 20 across the four outcome columns.

| Case | Both | F only | C only | Neither | F minus C |
|---|---:|---:|---:|---:|---:|
| Rapid steps | 19 | 0 | 0 | 1 | 0 |
| Toe support | 11 | 5 | 2 | 2 | +3 |
| Flight | 16 | 0 | 4 | 0 | -4 |

For toe support, subtracting 13 successes from 16 hides seven changes of outcome. F passed the walking screen on five starts where C failed and failed on two where C passed. Both failed on two other starts. In flight, C succeeded on every start. F lost four through two falls, one dragging failure and one symmetry failure. For rapid steps, the two arms failed on the same single start. In every case, walking validity accounts for the entire difference in joint success.

## Changes below the event thresholds

The paired gait measurements answer a narrower question. How did movement differ when both policies walked well enough to measure it? This restriction leaves 19 rapid-step pairs, 11 toe pairs and 16 flight pairs. It excludes every gain and loss in Table 4, so these averages cannot explain what happened on the starts where success changed.

**Table 5. Mean measurements on walks valid in both C and F.** Deltas are F minus C. Differences in percentages use percentage points (pp). Here $n$ counts paired starts.

| Case | Measure | n | C | F | Delta |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rapid steps | Step rate (Hz) | 19 | 3.335 | 3.335 | 0.000 |
| Rapid steps | Foot separation (cm) | 19 | 29.094 | 29.094 | 0.000 |
| Toe support | Loaded heel height (cm) | 11 | 1.721 | 1.537 | -0.184 |
| Toe support | Above 5 cm (%) | 11 | 12.749 | 11.557 | -1.192 pp |
| Toe support | Missed lowering (%) | 11 | 0.000 | 0.478 | +0.478 pp |
| Flight | Unsupported time (%) | 16 | 0.239 | 0.855 | +0.616 pp |
| Flight | Longest interval (ms) | 16 | 14.000 | 26.500 | +12.500 |

On all 11 shared toe walks, median loaded heel height was lower under F. Yet the worse foot missed more lowerings on one start. A lower typical height does not guarantee a qualifying lowering in every stance. In flight, unsupported time increased under F on 13 of 16 shared walks, and the mean longest interval increased by 12.5 ms. Neither case showed a target event on the shared walks.

# Discussion

## Follow the edit before interpreting the outcome

The twelve labels document twelve reward conditions but correspond to eight distinct policy and trajectory pairs according to the archived hashes. H and F selected the same coefficients and shared both hashes in every case. In rapid steps, C also matched them. Keeping each label makes the editor choices visible. Counting these matches as independent replications would exaggerate the evidence. In particular, the format comparison yielded no difference in the reward through which presentation could affect learning.

For toe support, C selected a speed weight of 0.8 while H and F selected 1.0. After the ramp, C therefore trained against references of 1.14 and 1.46 m/s for the two commands. H and F used 1.10 and 1.50 m/s. C produced a larger average speed separation among its surviving walks, yet it also lost more starts. Averages among survivors and success over all attempts answer different questions.

For flight, only C chose an action-change penalty. Its four additional successes could reflect this choice, the specific training run or both. With one request per context and one training seed per case we cannot isolate a general benefit of that penalty. The experiment also lacks a separately chosen, fixed-coefficient comparator for measuring the added value of the language model.

## A retained repair can coexist with a different gait problem

All 19 valid rapid-step walks under F exceeded the separate 10% flight threshold. All 16 valid toe-support walks under F met the rapid-step warning, as did 12 of 13 under C. Both patterns were also common under U. They illustrate why the target must be named. A controller can preserve one correction and still exhibit an undesirable movement.

These warnings do not establish that the new edit introduced the behavior. The toe repair had already produced rapid steps during development. Counting that outcome as a recurrence of a previously repaired rapid-step problem would change the question for this case.

## Limits of the comparison

The original study selected three successful repairs after exploring several gait screens and adaptation schedules. Cases differ in training budget, gain and reward design. We therefore interpret the signs of the paired changes case by case. These data support no population estimate across new seeds, editor samples, tasks, robot bodies or three-dimensional motion. Heel height is a kinematic proxy. The simulator measures load on the whole foot and cannot localize pressure at the toe or heel. These thresholds have no clinical interpretation.

Even where F and C selected different rewards, C already had zero observed target events among valid walks. There was no observed count left to reduce. Moreover, the policies determined which starts yielded valid walks, so equal observed rates can describe different sets of starts. These data establish neither prevention nor equivalence. A follow-up could first identify a setting with measurable recurrence on independent development starts, freeze the criteria and evaluate all conditions on fresh starts and training seeds.

# Conclusion

Across three selected repairs, all 154 valid walks under edited rewards met the speed criteria and avoided the original fault. On matched starts, structured history gained three joint successes for toe support, lost four for flight and tied current information for rapid steps. Those differences trace to walking failures. The two history formats yielded identical edits, and no valid walk under current information showed the target. Whether a repair history can prevent recurrence remains open.

# References

[1] Wenhao Yu et al. [Language to Rewards for Robotic Skill Synthesis](https://arxiv.org/abs/2306.08647). arXiv:2306.08647, 2023.

[2] Yecheng Jason Ma et al. [Eureka: Human-Level Reward Design via Coding Large Language Models](https://arxiv.org/abs/2310.12931). arXiv:2310.12931, 2023.

[3] Joar Skalse, Nikolaus H. R. Howe, Dmitrii Krasheninnikov and David Krueger. [Defining and Characterizing Reward Hacking](https://arxiv.org/abs/2209.13085). arXiv:2209.13085, 2022.

[4] Farama Foundation. [Walker2D](https://gymnasium.farama.org/environments/mujoco/walker2d/). Gymnasium MuJoCo environment documentation, Walker2d-v5.

[5] Peter Henderson et al. [Deep Reinforcement Learning that Matters](https://arxiv.org/abs/1709.06560). arXiv:1709.06560, 2017.

[6] Rishabh Agarwal et al. [Deep Reinforcement Learning at the Edge of the Statistical Precipice](https://arxiv.org/abs/2108.13264). arXiv:2108.13264, 2021.

[7] John Schulman, Filip Wolski, Prafulla Dhariwal, Alec Radford and Oleg Klimov. [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347). arXiv:1707.06347, 2017.

[8] Tianbao Xie et al. [Text2Reward: Reward Shaping with Language Models for Reinforcement Learning](https://text-to-reward.github.io/). ICLR, 2024.

[9] Hojoon Lee et al. [Reward Design Agent for Reinforcement Learning](https://rlj.org/papers/lee2026reward). Reinforcement Learning Journal, 7, 2026.

# Appendix A. Training and measurement details

The actor and critic each used two 64-unit tanh hidden layers. The policy combined mirrored left and right action means and pooled observation moments. PPO used a learning rate of 0.000075, discount 0.99, generalized advantage estimation with $\lambda=0.95$, ten epochs and minibatches of 256. Each environment normally contributed 50 actions per rollout, shortened to 25 for alignment at two-million-step boundaries.

For rapid steps and toe support with positive speed weight, the soft length reference scaled with the square root of the speed reference relative to 1.30. The duration reference used the inverse factor. At command changes the consistency width doubled for 50 actions. For rapid steps, after four million transitions the controller paid for slow overshoot and fast undershoot over 25-action windows with factors three and two. At ten million the training procedure reloaded each checkpoint, retained optimizer and observation statistics, restarted the simulator and random streams, and discounted extra placement credit for slow overshoot.

For toe support, an additional tracking cost began after two million transitions, skipping the first 250 actions of each episode. Its half-strength weight doubled for fast undershoot. Flight used the added half-strength cost after two million transitions and retained its support penalty. The additional costs scaled with $w$.

# Appendix B. Computing environment and score reproduction

**Training and evaluation.** All twelve conditions ran on an AMD Ryzen 7 9800X3D CPU under Windows 11 with 32 GB of DDR5 memory. Each PPO fit used 128 parallel environments. The runs used Python 3.13.3, PyTorch 2.14.1, Gymnasium 1.4.0 and MuJoCo 3.5.0.

**Device choice.** A preliminary Walker2d benchmark kept physics on the CPU and varied the device for policy inference and updates. With 128 environments and 128,000 timed steps per device, throughput was 12,227 steps/s on the CPU and 5,669 steps/s on an NVIDIA GeForce RTX 5080 (16 GB). The GPU served only in preliminary tests. Each rate covers simulation, sampling and updates in one default-reward run per device after 6,400 warmup steps. These measurements in `data/throughput.csv` describe that benchmark alone.

**Score reproduction.** The archived Walker2d analysis package (`README.md` and `evidence/README.md`) documents the earlier flight protocol in `evidence/flight/Protocol.md` and the rapid-step and toe protocols in `evidence/paired/Protocol.md`. The first of 20 consecutive starts was 68010000 for rapid steps, 68020000 for toe support and 66030000 for flight. With Python 3.10 or later, run `python3 calculate.py` to rebuild the results from `data/Trials.csv`, `data/Sources.csv` and `data/scores/`. Run `python3 verify.py` for independent reconciliation against the score files and `python3 crosscheck.py` for the archived edits, assignments, development evidence, flight diagnostic and benchmark. This reanalysis used saved scores. The archive records policy and trajectory digests but omits the checkpoint binaries and raw traces needed to check those identities directly or replay the motion.
