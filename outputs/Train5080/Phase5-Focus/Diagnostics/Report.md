# Walker2d · Why the two speed checks missed

Both protocols changed the learned policies. Short-step training did little to separate speeds. Toe training produced a much larger speed difference, but only one trial crossed the required threshold. The original decisions remain on hold.

The two selected training seeds are 710002 and 840001. Each case uses 20 matched starts, with the order of fast and slow commands reversed on alternate trials. All speeds are in m/s. A pass requires a valid walk, retention of the target repair, mean absolute speed error at most 0.15 and a fast minus slow gap of at least 0.15 on the same trial. Eligibility requires 16 passes.

## Official endpoints

| Case | Arm | Valid walks | Repair retained | Gap | Joint |
|---|---|---:|---:|---:|---:|
| Rapid | Control | 20/20 | 20/20 | 0.0614 | 0/20 |
| Rapid | Variant | 19/20 | 19/20 | 0.0458 | 0/20 |
| Toe | Control | 20/20 | 20/20 | 0.0771 | 0/20 |
| Toe | Variant | 20/20 | 20/20 | 0.1434 | 1/20 |

All four fits completed 313 PPO updates and 78,130 optimizer steps each. Within each case the initial weights and first neutral rollout matched. The final weights differed. Both controls added the same number of transitions as their variants.

## Rapid · Both speeds fell together

The following comparison is restricted to the same 19 valid starts across all three policies. The remaining variant trial ended after 134 actions, before the first change of command.

| Policy | Slow | Fast | Gap |
|---|---:|---:|---:|
| Start | 1.3388 | 1.3799 | 0.0411 |
| Control | 1.3074 | 1.3697 | 0.0623 |
| Variant | 1.3107 | 1.3565 | 0.0458 |

The 0.5× excess-speed charge applied on all 454,209 eligible training windows. It averaged 0.1136 reward units per eligible action. The first reward difference at update six matched the recorded charge. The extra term operates during slow commands and does not directly score the difference between two commands. Relative to the starting policy both speeds fell on all 19 common starts. Relative to Control, the fast speed fell while the slow speed rose slightly. The exact cause within the optimizer or reward mix remains unresolved.

## Toe · A delayed response and a threshold effect

The speed gap increased and the speed error decreased on all 20 starts relative to Control. The mean gap in the first second of each command was 0.1165 (0/20 above or at 0.15). In the second second it was 0.1702 (20/20). Scoring uses the full two seconds. All 20 passed the error check, but only one passed the gap check.

## Frozen input check · exploratory only

The replay changes only the normalized command feature around its 1.30 reference. The physical commands, simulator start, test order, weights and running statistics stay fixed within each replay comparison. The same 20 trials had already informed the investigation. These checks do not change eligibility.

| Model | Input gain at replay | Walk | Repair retained | Gap | Joint |
|---|---:|---:|---:|---:|---:|
| Toe-Start | 1× | 20 | 20 | 0.0684 | 0 |
| Toe-Start | 2× | 20 | 20 | 0.1380 | 0 |
| Toe-Control | 1× | 20 | 20 | 0.0771 | 0 |
| Toe-Control | 2× | 20 | 20 | 0.1552 | 18 |
| Toe-Variant | 1× | 20 | 20 | 0.0736 | 0 |
| Toe-Variant | 2× | 20 | 20 | 0.1434 | 1 |
| Rapid-Control | 1× | 20 | 20 | 0.0614 | 0 |
| Rapid-Control | 2× | 20 | 20 | 0.1229 | 0 |
| Rapid-Variant | 1× | 19 | 19 | 0.0458 | 0 |
| Rapid-Variant | 2× | 19 | 19 | 0.1137 | 0 |

Toe-Control at 2× reached 18/20 in hindsight. Its 16th highest gap was just 0.1518. This is a narrow margin. Keeping gain at 2× during training and inference yielded 1/20. The old endpoint already produced a gap of 0.1380 at 2×, so the full observed improvement cannot be attributed to additional optimization.

## Intermediate policies · exploratory only

Each saved policy used its own training gain. The table reports the mean gap on valid walks and the joint pass count out of 20. No checkpoint replaced the final policy.

| Model | 505,600 | 1,004,800 | 1,504,000 | 2,000,000 |
|---|---:|---:|---:|---:|
| Rapid-Control | 0.0384 (0) | 0.0484 (0) | 0.0505 (0) | 0.0614 (0) |
| Rapid-Variant | 0.0466 (0) | 0.0501 (0) | 0.0614 (0) | 0.0458 (0) |
| Toe-Control | 0.0672 (0) | 0.0715 (0) | 0.0695 (0) | 0.0771 (0) |
| Toe-Variant | 0.1402 (0) | 0.1425 (2) | 0.1417 (0) | 0.1434 (1) |

## Holding the command · timing diagnostic

Two replays share two seconds at 1.30 and exactly the same state at the switch. One holds 1.10 and the other holds 1.50 for six seconds. Reported gaps use completed pairs. This test removes direct reversals and changes duration, so it cannot serve as the official speed check.

| Policy | Complete pairs | 0–2 s | 2–4 s | 4–6 s |
|---|---:|---:|---:|---:|
| Rapid-Control | 20 | 0.0779 | 0.1060 | 0.1044 |
| Rapid-Variant | 19 | 0.0611 | 0.0850 | 0.0837 |
| Toe-Control | 20 | 0.0783 | 0.0889 | 0.0874 |
| Toe-Variant | 20 | 0.1539 | 0.1737 | 0.1706 |

## Matched physical states

Rapid at 1× on 3,325 control states. Changing only the command produced an RMS difference of 0.0377 in Control and 0.0379 in Variant across the six actions. These measurements describe sensitivity, not a direct measure of forward speed.

Toe at 2× on 3,500 control states. Changing only the command produced an RMS difference of 0.1361 in Control and 0.1213 in Variant across the six actions. These measurements describe sensitivity, not a direct measure of forward speed.

[Original results](../Summary.md) · [Replay trials](ReplayTrials.csv) · [Timing](Held.json) · [Intermediate policies](Progress.json) · [Matched states](ActionResponse.json) · [Toe replays](ToeGain.json) · [Rapid replays](RapidGain.json)
