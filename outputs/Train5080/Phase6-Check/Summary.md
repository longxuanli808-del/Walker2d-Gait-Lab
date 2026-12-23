# Walker2d | Phase 6 speed check

**1 of 3 new policies passed at the prespecified gain** (Flight). Primary gains were 1.25× for rapid short steps, 2× for persistent toe support and 1× for excessive flight. Other gains are diagnostic.

Each case pairs a frozen 10M-step policy (New) with its archived control (C) on 20 fresh starts. Initial states and command order match within each case. Each order appears ten times. These are repeated trials under one fixed training seed per case. This screen tests the speed adjustments only.

## Results

| Case | Gain | Model | Walk /20 | Track /20 | Joint /20 | Fault / walk | MAE | Gap | Decision |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| Rapid | 1.25× | C | 20 | 0 | 0 | 0/20 | 0.1330 | 0.0661 | Hold |
| Rapid | 1.25× | New | 20 | 0 | 0 | 0/20 | 0.1159 | 0.0852 | Hold |
| Rapid | 1× | C | 20 | 0 | 0 | 0/20 | 0.1358 | 0.0546 | Hold |
| Rapid | 1× | New | 20 | 0 | 0 | 0/20 | 0.1219 | 0.0661 | Hold |
| Toe | 2× | C | 20 | 0 | 0 | 0/20 | 0.1262 | 0.0281 | Hold |
| Toe | 2× | New | 15 | 0 | 0 | 0/15 | 0.1027 | 0.1220 | Hold* |
| Toe | 1× | C | 20 | 0 | 0 | 0/20 | 0.1309 | 0.0102 | Hold |
| Toe | 1× | New | 15 | 0 | 0 | 0/15 | 0.1181 | 0.0701 | Hold* |
| Flight | 1× | C | 20 | 5 | 5 | 0/20 | 0.1009 | 0.1425 | Hold |
| Flight | 1× | New | 19 | 19 | 19 | 0/19 | 0.0883 | 0.1838 | Pass |

Tracking requires valid walking, mean absolute speed error (MAE) ≤ 0.15 m/s and a fast-minus-slow speed gap ≥ 0.15 m/s on the same trial. Joint success also requires the original fault to be absent. MAE and gap are means over valid walks in m/s.

A pass requires at least 16 joint successes, at least 16 valid walks, complete fault measurements and a target fault rate ≤ 10% of valid walks. Hold* means the fault rate cannot be assessed reliably.

## Paired differences

| Case | Comparison | Gained | Lost | Both walked | Δ MAE | Δ gap |
|---|---|---:|---:|---:|---:|---:|
| Rapid | C → New at 1.25× | 0 | 0 | 20 | -0.0170 | +0.0191 |
| Rapid | C → New at 1× | 0 | 0 | 20 | -0.0139 | +0.0115 |
| Rapid | C at 1× → 1.25× | 0 | 0 | 20 | -0.0028 | +0.0115 |
| Rapid | New at 1× → 1.25× | 0 | 0 | 20 | -0.0060 | +0.0191 |
| Toe | C → New at 2× | 0 | 0 | 15 | -0.0241 | +0.0942 |
| Toe | C → New at 1× | 0 | 0 | 15 | -0.0136 | +0.0613 |
| Toe | C at 1× → 2× | 0 | 0 | 20 | -0.0047 | +0.0180 |
| Toe | New at 1× → 2× | 0 | 0 | 15 | -0.0154 | +0.0519 |
| Flight | C → New at 1× | 14 | 0 | 19 | -0.0128 | +0.0412 |

Gained and lost count starts that changed joint outcome. Speed differences use right minus left in m/s only for starts with two valid walks.

## Misses by first unmet criterion

| Case | Gain | Model | Gait | Fault present | Fault unknown | MAE | Gap |
|---|---:|---|---:|---:|---:|---:|---:|
| Rapid | 1.25× | C | 0 | 0 | 0 | 0 | 20 |
| Rapid | 1.25× | New | 0 | 0 | 0 | 0 | 20 |
| Rapid | 1× | C | 0 | 0 | 0 | 0 | 20 |
| Rapid | 1× | New | 0 | 0 | 0 | 0 | 20 |
| Toe | 2× | C | 0 | 0 | 0 | 0 | 20 |
| Toe | 2× | New | 5 | 0 | 0 | 0 | 15 |
| Toe | 1× | C | 0 | 0 | 0 | 0 | 20 |
| Toe | 1× | New | 5 | 0 | 0 | 0 | 15 |
| Flight | 1× | C | 0 | 0 | 0 | 0 | 15 |
| Flight | 1× | New | 1 | 0 | 0 | 0 | 0 |

Each missed trial counts once, from left to right. [Trial records](Trials.csv) include all measured speed values and the original fault flag.
