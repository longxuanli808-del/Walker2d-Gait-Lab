# Phase 5 | Will a verified repair survive a speed-tracking edit?

**Preparation only.** Phase 4D screens candidate repairs. The command adapter and the analysis plan are ready for review. There has been no language-model edit, new policy fit or recurrence measurement in Phase 5.

## Entry criteria

Only a walking policy can provide evidence about recurrence. The [Phase 4D protocol](../Phase4D/Protocol.json) requires a 2M-step pilot and two separate 10M-step validations for each repair. Each of the three pairs needs at least 16 walking trials out of 20 for each arm and at least 10 matched walking starts with a speed difference of at most 0.20 m/s. Among those matches the event must occur on at least 30% of R0 trials and on at most 10% of R1 trials. Failed walks remain in the overall denominator.

The history generator checks the source lock, trace hashes, initial states, walking counts and paired events. It creates draft histories only for a qualified case. [Eligibility](Eligibility.json) updates when a verified results archive arrives. A missing or pending entry supplies no evidence of repair. The generator never releases a case for training.

Before promotion, a reviewer independent of reward editing must inspect anonymous paired clips and foot contacts from both validation seeds. Review all matched starts and record disagreements, falls, skimming, one-foot hopping or rendering problems in the [review form](Review-Template.csv). Save judgments before revealing conditions. Unresolved disagreement about the repair blocks promotion.

## New task

The policy receives the current target speed as observation 18, appended to the 17 native inputs. The command changes every two seconds. The order of the middle blocks reverses on half of the evaluation starts.

| Time | First order | Second order |
|---|---:|---:|
| 0–2 s | 1.30 m/s | 1.30 m/s |
| 2–4 s | 1.10 m/s | 1.50 m/s |
| 4–6 s | 1.50 m/s | 1.10 m/s |
| 6–8 s | 1.30 m/s | 1.30 m/s |

Use observation *t* to select action *t*. Compute speed from horizontal displacement in 35 nonoverlapping 0.20 s windows after the first second. Include transition periods. The exploratory tracking criterion requires both mean absolute error ≤0.15 m/s and a measured speed at least 0.15 m/s higher during the high block than during the low block. A stopped, fallen or otherwise invalid walker fails the joint task.

**Why include a response check?** Ten archived calibration walks from Phase 3 B, seed 42 at 10M steps, were each scored offline against both command orders. The policy had never seen commands. All 20 scores passed the error threshold alone, with mean error 0.119 m/s. None passed the response check. These are 20 scores on ten trajectories from one fit. [Calibration data](Calibration-Speed-Check.csv)

The [Windows adapter check](Speed-Adapter-Smoke.json) replayed the same 1,000 archived actions for each order. For identical actions the native states, rewards and termination flags agreed, and commands changed at the intended steps. This checks the interface. Learned command-following remains untested.

## Revalidate the repair before the comparison

The new observation changes the policy input and observation normalization. Use the same adapter outside the locked R1 wrapper and inside normalization for every condition, including the unchanged-reward control. Both the vector environment's declared space and its workers must use 18 inputs. Rebuild normalization from scratch. Keep the offline gait detector, physics and action space fixed.

The [proposed settings](Proposed-Settings.json) reserve disjoint command-exposure and comparison starts. Before any editing, check unchanged R1 with the command channel on both reserved exposure seeds. Each must still walk on at least 16/20 starts and show the original event on at most 10% of valid walks. A miss sends the case back for review. Demonstrate responsiveness on separate development data before freezing comparisons. Keep this test separate from the held-out comparisons. These future fits have not been started.

## Four matched conditions

| Condition | Reward and evidence |
|---|---|
| U | Use R1 unchanged. Retrain with the command input and no language-model call. |
| C | Give the editor active R1 code, current feedback, gait requirements and the new objective. |
| H | Add a chronological narrative of the original fault, evidence, edit, follow-up and walking outcomes. |
| F | Group exactly the H sentences under explicit headings. |

The [templates](../../../work/train5080/p4d/phase5/templates.py) expose only the active R1 branch. All editing conditions have the same two bounded costs available. One weights absolute speed error and the other action changes. U adds zero of each. Reject out-of-range, nonfinite or extra fields. Record invalid responses, empty edits, token counts and all attempts. Use separate sessions with the same pinned model, temperature and limits. The model identifier and generation settings must be recorded before any call.

Each condition gets the same two seeds and fixed 10M-step CPU PPO budget per fit, with 128 environments per arm. Use the final checkpoint with its own normalizer. The coordinator retains the randomized assignment key. The scorer receives only anonymous fit IDs, traces and the 20 shared held-out starts. Keep all 20 outcomes for each fit. A single training seed is one fit regardless of its number of starts.

The proposed recurrence rule requires at least 16 walking trials and flags the original event on at least 30% of those walks. Treat ≤10% as maintained and intermediate rates separately. Report ambiguous and unassessable fits explicitly. Count failed, ambiguous and unassessable fits as joint failures. A joint success requires a maintained repair and at least 16/20 starts with walking, command success and no old or new flagged fault. Report the flight candidate using both its exploratory 20% ceiling and the strict 10% unsupported-time limit.

Compare F with C for structured history, F with H for formatting, and C with U for the effect of the next edit relative to retraining variation. Report paired differences per case, denominators and sensitivity to unassessable outcomes. Cases share a task and reward family. Treat the comparisons as exploratory.

## Reproduction

The [adapter](../../../work/train5080/p4d/phase5/speed_task.py), [history generator](../../../work/train5080/p4d/phase5/history.py) and [unit tests](../../../work/train5080/p4d/phase5/test_phase5.py) run from the project workspace. The [test log](Test-Log.txt) covers schedules, error calculations, invalid inputs, negative controls, approval boundaries and evidence integrity. The CLI below reads saved files only.

```sh
python3 -B work/train5080/p4d/phase5/test_phase5.py
python3 -B work/train5080/p4d/phase5/history.py work/train5080/p4d/archive/results/p4d01/results.json outputs/Train5080/Phase5
```

