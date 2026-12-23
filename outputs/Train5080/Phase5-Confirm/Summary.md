# Walker2d | Rapid short steps, fresh-start confirmation

**Passed with 18 of 20 joint successes** at a fixed 1.25× command gain. The predeclared minimum was 16. The original unit-gain evaluation remains on record.

| Schedule | Valid walks | Repair retained | Joint passes |
|---|---:|---:|---:|
| Slow first | 9/10 | 9/10 | 9/10 |
| Fast first | 9/10 | 9/10 | 9/10 |
| Overall | 18/20 | 18/20 | 18/20 |

Among 18 valid walks, 0 showed rapid short steps. Mean absolute speed error was 0.0960 m/s and the mean fast minus slow speed gap was 0.1985 m/s. Each valid trial was assessed individually against a maximum error of 0.15 m/s and a minimum gap of 0.15 m/s.

## Trials that missed the joint criterion

- Reset 64010010 (slow first) ended at 2.440 s. Outcome was early termination.
- Reset 64010013 (fast first) ended at 2.288 s. Outcome was early termination.

The first speed change occurs at 2 seconds. Invalid trials count toward the 20 starts and cannot establish retention.

This panel tests one selected policy and its calibrated command input. It uses new simulation starts with fixed training seed 710002. It does not establish reproducibility across training seeds or predict outcomes after later edits to the reward. The separate comparison uses the original repaired controller and omits the 1.25× gain.

[Locked protocol](Protocol.md) · [Trial records](Trials.csv) · [Run record](results.json) · [Previous gain screen](../Phase5-Gain/Summary.md)
