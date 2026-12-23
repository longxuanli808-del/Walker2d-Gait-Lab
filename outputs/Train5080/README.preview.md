# Do Reward Fixes Survive Task Adaptation? Evaluating Repair Retention and Failure Recurrence in LLM-Guided Reward Design

*Walker2d research log · README draft · 17 December 2026*

When a language model edits a walking reward to teach a new skill, does seeing the history of an earlier repair help it avoid reintroducing the same fault?

**One of the three selected cases qualified for the history experiment.** In the excessive-flight case, a stronger speed-tracking cost produced 19 successful trials out of 20. Rapid steps and toe support did not qualify. All three independent editors proposed the same change for the eligible case. This limits what we can learn about the effect of providing repair history.

## What counts as a recurrence?

We follow one specific fault through three versions of a reward.

| Version | Question | Evidence |
|---|---|---|
| R0 · Baseline | Can we observe the fault during valid walking? | The walker stays upright, alternates its feet and exhibits the target behavior. |
| R1 · Repair | Does the fault decline while walking remains viable? | We compare valid walks from the same starting states at similar speeds. |
| R2 · Next edit | Does that same fault return when the walker learns to change speed? | We score walking, response to speed commands and the original fault separately. This comparison is pending. |

A fall gives us no way to measure the old gait fault. We keep it in the failure count. If a different gait problem appears, we record it separately.

## Why we changed the walking test

**Phases 1–3.** We checked the simulator, checkpoint recovery and replay, then [benchmarked CPU and GPU execution](PPO-b03.csv). We trained planar Walker2d-v5 policies with PPO using 128 parallel environments on CPU. At 10 million steps, the gait-shaped reward passed the original walking test in **39 of 40** trials across two validation seeds. The stock reward passed in **0 of 40**. [Baseline comparison](AB/AB-Results.html) · [Gait results](Phase3/Gait-Summary.csv)

**Phase 4.** An early repair exposed a flaw in that test. In pair 9, the walker averaged **1.30 m/s** while its right foot stayed ahead throughout all 20 measured intervals. The feet could take turns bearing weight without taking turns leading. We added checks for changes of lead, swing clearance, symmetry and dragging. [Foot traces](Phase4/Pair9-Foot-Lead.html) · [Audit interpretation](Phase4D/Review/Interpretation.md)

The revised test also needed scrutiny. A fixed minimum step length excluded walkers that took short, alternating steps, one of the behaviors we wanted to study. After inspecting these outcomes, we revised the rule and retained both sets of scores. [Retrospective scoring audit](Phase4E20/Historical-review.md)

## How we chose the three cases

We first asked whether a repair would work across three training seeds per behavior. In the [first replication](Phase4E16/Results.md), one of nine planned comparisons passed. After further development, the [second replication](Phase4E22/Results.md) produced **0/3** passes for rapid short steps, **1/3** for persistent toe support and **1/3** for excessive flight. No behavior met the planned three-of-three criterion.

The rapid-step controls explain why the distinction matters. All three lost the fault with additional training under the unchanged reward. Those trials could not establish how much the reward edit contributed.

We then narrowed the study to three fixed cases. **We chose one successful development pair per behavior after reviewing the results.** Each pair showed the fault in the control, a clear reduction after repair and 20 valid matches. This selection lets us follow specific repairs. It cannot estimate the probability of success on a new training seed.

| Target | Fixed training seed | Baseline → repair on 20 matched starts | Model history |
|---|---:|---|---|
| Rapid short steps | 710002 | 20 affected walks → 0 | [Two 4M-step continuations from the same 8M-step policy](Phase4E19/Results.md) |
| Persistent toe support | 840001 | 20 affected walks → 0 | [Matched 8M-step policies trained from scratch](Phase4E21/Results.md) |
| Excessive flight | 830002 | Mean time with neither foot supporting the body fell from 18.35% to 0.31% | [Matched 8M-step policies with a gradual support penalty in the repair](Phase4E20/Results.md) |

Each row reports repeated evaluations of one trained pair. The 20 starts measure sensitivity to starting conditions. The three rows use different metrics, so we report each case separately. [Checkpoint identities and reward histories](Phase5-Fixed/Cases/Readme.md)

**An important side effect.** In the toe case, all 20 repaired walks also developed rapid short steps. We recorded that as a new behavior. This policy had no documented prior repair for rapid steps, so the observation cannot establish recurrence.

## Phase 5 · Can a repaired walker learn to change speed?

The three archived pairs passed a fresh evaluation at fixed speed. We then tested whether the training procedure could accommodate a speed command. We supplied the command to both groups. *Preserve* kept the original repair reward. *Respond* added a speed-error penalty. For rapid steps we resumed the shared 8M-step source policy. For toe support and flight we restarted from the original initial weights. These runs did not continue from the three completed repairs.

| Case | Preserve | Respond |
|---|---|---|
| Rapid short steps | 20/20 walked without the original fault. | 20/20 retained the repair. The fast and slow blocks differed by only 0.060 m/s on average. All 20 missed the 0.15 m/s minimum. |
| Persistent toe support | 14/20 walked without persistent toe support. Six ended early. | All 20 ended at 0.048 s. The first speed change was scheduled for 2 s. |
| Excessive flight | 15/20 met the walking criteria. Eight of those 15 retained the repair. | All 20 ended at 0.048 s. We could not assess flight during walking. |

The speed penalty applied at full strength from the first action, while the original reward still favored 1.30 m/s. These are possible explanations. The pilot tested one penalty setting and cannot isolate the cause. [Pilot protocol](Phase5-Fixed/Protocol.md) · [All 120 trials](Phase567/Trials.csv) · [Termination audit](Phase567/Termination-audit.json)

## Adapting the repaired policies

**Second Phase 5 pilot.** Each pair started from identical copies of a completed repair. Adding the speed input left the initial actions unchanged on all sampled states. Preserve continued with the original reward. Respond gradually shifted the speed target from 1.30 m/s to the command over the first 500,000 of 2 million new steps. We changed both the initialization procedure and the reward schedule, so this comparison cannot isolate their separate effects. [Adaptation protocol](Phase5-Adapt/Protocol.md)

**Admission to Phases 6–7.** Each Preserve policy walked without its target fault in all 20 trials. Respond needed to pass at least 16 of the same 20 starts per case. Each success required valid walking, no target fault, a mean absolute speed error at most 0.15 m/s and a fast–slow speed difference of at least 0.15 m/s.

**The limiting factor was speed response.** One rapid-step trial ended at 1.352 s. All 59 valid walks met the speed error limit, yet none reached the required speed difference. The average differences were 0.017 m/s for rapid steps, 0.057 m/s for toe support and 0.077 m/s for flight. An agent that walks near the middle speed can have a low average error while barely responding to changes. All three cases stopped at the admission check. [Second pilot results](Phase5-Adapt/Summary.md) · [All 120 trials](Phase5-Adapt/Trials.csv) · [Admission records](Phase67-Adapt/results.json)

**Paired continuation.** We copied the 2M-step Respond policy twice for each case. Both copies received another 2M steps. A kept the current reward and B increased the speed-error cost by 50%. Each pair shared the same 20 fresh starts. Either arm could qualify its case by meeting the existing 16/20 threshold. We also replayed the frozen 2M policies on these starts for context.

The excessive-flight policy increased its mean fast–slow gap from 0.077 m/s at the starting checkpoint to 0.124 in A and 0.161 in B. Both arms retained the original repair on all 20 trials. Only B passed, with 19 joint successes. Neither arm reached the response threshold on any valid walk for the other two cases. [Paired results](Phase5-AB/Summary.md) · [Trial data](Phase5-AB/Trials.csv) · [Speed windows](Phase5-AB/SpeedWindows.csv)

**Phase 6 launch and Phase 7 evaluation plan.** For excessive flight, all four conditions start from the same Phase 4 repair and receive 10 million steps each. Phase 7 scores anonymized trajectories on shared, unseen starts. The editor can change the speed reference and add a motion cost. The 1.5× error multiplier used in pilot B lies outside this editor's choices. The pilot demonstrates feasibility under that stronger cost. [Comparison protocol](Phase67-AB/Protocol.md)

| Condition | Information available to the reward editor |
|---|---|
| U | Continue training with the unchanged reward. No editor is involved. |
| C | Current reward, observed behavior and the new task. |
| H | The same material plus a chronological account of the earlier repair. |
| F | The same facts as H grouped under explicit headings. |

The three editors independently chose a speed weight of 1.0 and a motion weight of 0.0. All three edited conditions therefore have the same reward under this fixed seed. We can describe the agreement and compare the shared change with U. Differences between C, H and F cannot establish that one presentation of history produces a better reward. Repeated runs of the same edit do not add independent training seeds. We retain the [original comparison protocol](Phase567/Protocol.md) for reference.

**Phases 8–9.** A separate 3D Humanoid test remains optional. The current results cover planar Walker2d. The final report will include the analysis code, training settings, exclusions and failed runs.

<details>
<summary><strong>Appendix A · Earlier experiments, exclusions and scoring revisions</strong></summary>

| Run | What the records show |
|---|---|
| [Initial nine pairs](Phase4/Repair-Histories.md) and [4B–4D audit](Phase4D/Review/Walking-Audit.md) | The retrospective 4D screen accepted 0 of 720 trials from 38 checkpoints. Of those trials, 696 lasted eight seconds. This result applies to that version of the screen. |
| [4E.1–7](Phase4E7/Phase4E7-Report.md) | Early rapid-step experiments showed that the apparent repair depended on the training checkpoint. The 8M-step B policy later supplied the shared starting point for the rapid-step case. |
| [4E.8–12](Phase4E12/Phase4E12-Report.md) | Early heel experiments continued a rapid-step policy. We later trained the selected toe case independently. |
| [4E.13–15](Phase4E14/Phase4E14-Report.md) | Extending the flight control to match the repair budget left only 8/20 valid control walks at 10M steps. |
| [4E.17](Phase4E17/Results.md) and [4E.18](Phase4E18/Results.md) | Independent toe screening found a walking baseline with persistent toe support. The first repair also introduced rapid steps. |
| [4E.19–21](Phase4E20/Historical-review.md) | A wider audit changed the walking classification of 77 of 5,420 records. One of 24 paired decisions changed, for the fixed-penalty version of 830002. The selected flight repair used a gradual penalty. The audits overlap. |
| [4E.23](Phase4E23/Results.md), [4E.24](Phase4E24/Results.md) and [4E.25](Phase4E25/CANCELLED.json) | We reviewed 56 checkpoints, screened 16 additional policies and cancelled the planned replication before it started. |

</details>

<details>
<summary><strong>Appendix B · Training time from the first three-seed replication through the first speed pilot</strong></summary>

This accounting starts at 4E.16. Earlier training, offline analysis and waiting between queues are outside this window. Time includes evaluation and checkpoint saves within a running job. Concurrent intervals count once.

| Completed work | Training jobs | New environment steps | Elapsed training time |
|---|---:|---:|---:|
| [4E.16](Phase4E16/Results.md) · First replication | 20 | 166M | 2 h 06 min 55 s |
| [4E.17–21](Phase4E21/Results.md) · Development | 41 | 256M | 3 h 19 min 47 s |
| [4E.22](Phase4E22/Results.md) · Second replication | 17 | 112M | 1 h 24 min 29 s |
| [4E.24](Phase4E24/results.json) · Additional screening | 16 | 64M | 51 min 25 s |
| [Phase 5](Phase567/Summary.md) · Speed pilot | 6 | 40M | 35 min 02 s |
| **Total for this window** | **100** | **638M** | **8 h 17 min 38 s** |

The replication rounds used 3 h 31 min 24 s. They tested whether the repairs repeated across seeds. The selected checkpoints came from development runs, and we retain the replication outcomes alongside them.

The second speed pilot ran after this accounting window. Its six fits added 12 million steps in 9 min 22 s, including evaluation. The paired continuation added another 12 million steps in 9 min 33 s, including endpoint evaluations.

</details>
