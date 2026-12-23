# Walker2d | Phase 6 interim results

Verified 3 of 7 new policies. Each endpoint represents 10 million additional steps from the Phase 4 repair. Each policy faced 20 test starts, half slow-first and half fast-first. The trials share one training seed within each direction.

## Speed diagnostics

Each candidate uses its prior continuous run as the control, with matched starts, command order and gain. Rapid uses 1.25× and Toe uses 2× at evaluation. These are development checks. A pass requires confirmation on fresh starts.

| Policy | Walk /20 | Joint /20 | Faults / walks | Slow (m/s) | Fast (m/s) | Gap (m/s) | MAE (m/s) | Ends before 2 s | Original repair | Overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Rapid-Prior | 20 | 0 | 0/20 | 1.3406 | 1.4258 | 0.0852 | 0.1159 | 0 | Maintained | Hold |
| Rapid-Slow | 20 | 0 | 0/20 | 1.3186 | 1.4388 | 0.1201 | 0.1102 | 0 | Maintained | Hold |
| Toe-Prior | 15 | 0 | 0/15 | 1.1919 | 1.3139 | 0.1220 | 0.1027 | 5 | Not assessable | Hold |
| Toe-Start | 20 | 0 | 0/20 | 1.1989 | 1.2868 | 0.0879 | 0.1195 | 0 | Maintained | Hold |

## Excessive flight

The comparison remains blinded until all four arms finish and pairing is verified.

| Policy | Walk /20 | Joint /20 | Faults / walks | Slow (m/s) | Fast (m/s) | Gap (m/s) | MAE (m/s) | Ends before 2 s | Original repair | Overall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Flight-1 | 16 | 16 | 0/16 | 1.2184 | 1.4016 | 0.1832 | 0.0845 | 2 | Maintained | Pass |

## Reading the results

Each successful trial requires valid walking, no target fault, speed error at most 0.15 m/s and a fast-minus-slow gap of at least 0.15 m/s. The targets are 1.10 and 1.50 m/s. Speed means cover valid walks. Early endings precede the first speed change.

Passing requires at least 16 joint successes and a maintained repair. Recurrence is assessable only with at least 16 valid walks and complete measurements. At most 10% with the original fault counts as maintained, at least 30% as recurrent, and intermediate rates as ambiguous. Other faults remain descriptive.

[Individual trials](First-batch.csv) · [Study protocol](Protocol.md)
