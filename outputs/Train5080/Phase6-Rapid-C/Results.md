# Phase 6 · Rapid short steps · B and C

**C did not pass with 12/20 joint successes.** Archived B scored 14/20. C gained 3 passes and lost 5 on the same 20 starts.

C took 4 min 7 s including scoring and verification. Both fits started from Rapid-V2 at 10M steps and added 2M steps each. C increased the slow overspeed discount slope from 1.25 to 1.50. Both capped the discount at 50%.

## Results

| Policy | Valid walks /20 | Falls | Rapid flags | Unscored walks | Slow | Neutral | Fast | Gap | MAE | Joint /20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 20 | 0 | 0 | 0 | 1.3559 | 1.3993 | 1.5460 | 0.1901 | 0.1478 | 14 |
| C | 20 | 0 | 0 | 0 | 1.3385 | 1.3662 | 1.4961 | 0.1576 | 0.1150 | 12 |

Speeds and errors are in m/s, averaged over valid walks. Targets were 1.10, 1.30 and 1.50 m/s. A pass requires a valid walk with no rapid short steps, MAE ≤ 0.15 and fast minus slow speed ≥ 0.15 on that trial. The policy needs at least 16 passes, full Rapid scoring on valid walks and at most 10% Rapid flags among them. Flight and toe flags are descriptive only.

- B missed trials · High MAE (6).
- B secondary flags · 20/20 flight, 0/20 toe. The training discount removed 27.9% of slow-cue placement credit.
- C missed trials · Low gap (8).
- C secondary flags · 20/20 flight, 0/20 toe. The training discount removed 35.4% of slow-cue placement credit.

## Matched speed measurements · 20 starts where both walked

| Metric (m/s) | B | C | C minus B |
|---|---:|---:|---:|
| Slow speed | 1.3559 | 1.3385 | -0.0174 |
| Neutral speed | 1.3993 | 1.3662 | -0.0331 |
| Fast speed | 1.5460 | 1.4961 | -0.0500 |
| Speed gap | 0.1901 | 0.1576 | -0.0326 |
| Overall MAE | 0.1478 | 0.1150 | -0.0328 |
| Slow MAE | 0.2559 | 0.2385 | -0.0174 |
| Neutral MAE | 0.1146 | 0.0723 | -0.0423 |
| Fast MAE | 0.0894 | 0.0554 | -0.0340 |

## Passes by command order

| Command order after the neutral block | B | C | B only | C only | Both | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Slow first | 8/10 | 10/10 | 0 | 2 | 8 | 0 |
| Fast first | 6/10 | 2/10 | 5 | 1 | 1 | 3 |

Starting policy weights, normalization, Adam state, first rollouts, evaluation starts, initial-state hashes and command orders matched. Both used training seed 710002 and inference gain 1.25. These reused development starts assess a single pair of policies. They do not measure variability across training seeds.

[Trial records](Trials.csv) · [Protocol](Protocol.md) · [Verification](results.json)
