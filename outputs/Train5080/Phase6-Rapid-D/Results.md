# Phase 6 · Rapid short steps · C and D

**D did not pass the original panel with 10/20 successes.** C scored 12/20. On matching starts, D gained 3 passes and lost 5.

D took 4 min 9 s including original scoring and verification. Both fits started from the same Rapid-V2 checkpoint at 10M steps and added 2M steps. Both used a slow overspeed discount slope of 1.50 and a 50% cap.

D added a training reward for approaching the slow target in the first second after a fast command. Weight was 0.60 and the speed band was 0.40 m/s. Of 102,923 eligible steps, 94,181 received positive credit, totaling 18,423.13 reward units.

## Primary comparison

| Group | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C | 12/20 | 20/20 | 0/20 | 1.3385 | 1.4961 | 0.1576 | 0.1150 | 1.3545 | 1.3224 | 20/20 | 0/20 |
| D | 10/20 | 19/20 | 0/19 | 1.3539 | 1.5187 | 0.1649 | 0.1318 | 1.3896 | 1.3182 | 19/19 | 0/19 |

Speeds and errors use valid walks and m/s. Targets were 1.10, 1.30 and 1.50 m/s. Each pass requires a valid walk with no rapid short steps, MAE ≤ 0.15 and fast minus slow speed ≥ 0.15. The panel requires 16 passes, full scoring of valid walks and at most 10% Rapid flags among them. Flight and toe flags are descriptive.

- C missed trials · 8 Low gap. Falls 0. Unscored walks 0.
- D missed trials · 6 Low gap, 3 High MAE, 1 Fall. Falls 1. Unscored walks 0.

## Change by command order

Pass counts include every start. Speed and error changes use D minus C on starts where both walked. The first two speed columns split the slow segment by second.

| Order | C passes | D passes | Both walked | Slow 1st s | Slow 2nd s | Slow mean | Fast mean | Gap | MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Slow first | 10/10 | 6/10 | 9 | +0.0110 | -0.0061 | +0.0025 | +0.0082 | +0.0057 | +0.0136 |
| Fast first | 2/10 | 4/10 | 10 | +0.0532 | -0.0043 | +0.0245 | +0.0341 | +0.0096 | +0.0193 |

Starting weights, normalization, optimizer state, first rollouts, reset IDs, initial-state hashes and command orders matched. Both used training seed 710002 and inference gain 1.25. These reused development starts assess one pair of policies.

[Trial records](Trials.csv) · [Protocol](Protocol.md) · [Verification](results.json)
