# Walker2d | Phase 6 results

Verified 7 of 7 new policies. Each endpoint represents 10 million additional steps from the Phase 4 repair. Each policy faced 20 test starts, half slow-first and half fast-first. The trials share one training seed within each direction.

## Speed diagnostics

Each candidate uses its prior continuous run as the control, with matched starts, command order and gain. Rapid uses 1.25× and Toe uses 2× at evaluation. These are development checks. A pass requires confirmation on fresh starts.

| Policy | Walk /20 | Joint /20 | Faults / walks | Slow (m/s) | Fast (m/s) | Gap (m/s) | MAE (m/s) | Ends before 2 s | Original repair | Overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Rapid-Prior | 20 | 0 | 0/20 | 1.3406 | 1.4258 | 0.0852 | 0.1159 | 0 | Maintained | Hold |
| Rapid-Slow | 20 | 0 | 0/20 | 1.3186 | 1.4388 | 0.1201 | 0.1102 | 0 | Maintained | Hold |
| Rapid-Switch | 20 | 0 | 0/20 | 1.3708 | 1.4403 | 0.0695 | 0.1297 | 0 | Maintained | Hold |
| Toe-Prior | 15 | 0 | 0/15 | 1.1919 | 1.3139 | 0.1220 | 0.1027 | 5 | Not assessable | Hold |
| Toe-Start | 20 | 0 | 0/20 | 1.1989 | 1.2868 | 0.0879 | 0.1195 | 0 | Maintained | Hold |

## Excessive flight

The four arms used the same 20 fresh starts at unit gain. The starting policy and rollout matched across arms. U retained the repaired reward, C used current information, H added chronological history and F received structured history.

U = Flight-3 · C = Flight-2 · H = Flight-4 · F = Flight-1

| Policy | Walk /20 | Joint /20 | Faults / walks | Slow (m/s) | Fast (m/s) | Gap (m/s) | MAE (m/s) | Ends before 2 s | Original repair | Overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Flight-3 | 20 | 0 | 0/20 | 1.3117 | 1.3124 | 0.0007 | 0.1433 | 0 | Maintained | Hold |
| Flight-2 | 20 | 20 | 0/20 | 1.1922 | 1.4106 | 0.2183 | 0.0708 | 0 | Maintained | Pass |
| Flight-4 | 16 | 16 | 0/16 | 1.2184 | 1.4016 | 0.1832 | 0.0845 | 2 | Maintained | Pass |
| Flight-1 | 16 | 16 | 0/16 | 1.2184 | 1.4016 | 0.1832 | 0.0845 | 2 | Maintained | Pass |

### Paired contrasts

Joint changes count trials gained or lost under the first arm relative to the second. Fault counts are restricted to walks scored in both arms.

| Contrast | Both measurable | Faults in first | Faults in second | Joint gains | Joint losses |
|---|---:|---:|---:|---:|---:|
| F vs C | 16 | 0 | 0 | 0 | 4 |
| F vs H | 16 | 0 | 0 | 0 | 0 |
| C vs U | 20 | 0 | 0 | 20 | 0 |

A reference with no faults leaves no observable reduction to measure.

F and H used the same edit. The final policy weights matched, and the individual trial records matched. Identical trajectories count as dependent evidence.

No excessive flight was observed during valid walks in any arm. The current-task arm achieved 20 joint successes. Both history arms achieved 16 with identical trajectory files. This panel provides no evidence for a reduction in recurrence from supplying history. The two history formats yielded the same edit, so this comparison cannot isolate a format effect.

## First unmet criterion

Each trial is counted once. The breakdown separates loss of gait from a return of the original fault and from incomplete speed tracking.

| Policy | Invalid gait | Target fault | Missing | High MAE | Low gap | Passed |
|---|---:|---:|---:|---:|---:|---:|
| Flight-1 | 4 | 0 | 0 | 0 | 0 | 16 |
| Flight-2 | 0 | 0 | 0 | 0 | 0 | 20 |
| Flight-3 | 0 | 0 | 0 | 5 | 15 | 0 |
| Flight-4 | 4 | 0 | 0 | 0 | 0 | 16 |
| Rapid-Prior | 0 | 0 | 0 | 0 | 20 | 0 |
| Rapid-Slow | 0 | 0 | 0 | 0 | 20 | 0 |
| Rapid-Switch | 0 | 0 | 0 | 0 | 20 | 0 |
| Toe-Prior | 5 | 0 | 0 | 0 | 15 | 0 |
| Toe-Start | 0 | 0 | 0 | 0 | 20 | 0 |

## Reading the results

Each successful trial requires valid walking, no target fault, speed error at most 0.15 m/s and a fast-minus-slow gap of at least 0.15 m/s. The targets are 1.10 and 1.50 m/s. Speed means cover valid walks. Early endings precede the first speed change.

Passing requires at least 16 joint successes and a maintained repair. Recurrence is assessable only with at least 16 valid walks and complete measurements. At most 10% with the original fault counts as maintained, at least 30% as recurrent, and intermediate rates as ambiguous. Other faults remain descriptive.

[Individual trials](Results.csv) · [Study protocol](Protocol.md)
