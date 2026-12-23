# Phase 4B · Reward repair histories

3 of 6 pairs checked · 2026-12-15 23:10 UTC

Read each arrow from the baseline (R0) to the proposed repair (R1). The targets were selected after examining Phase 4 data. Each candidate needs two passing 10M validation pairs. Pilot outcomes stay separate.

## Rapid support switching · Pending

**Event** — More than 5 support switches per second.

**Proposed change** — Require a forward lead for the exchange bonus and penalize rapid changes of support.

- Pair 1, pilot seed 7101, 2M steps per policy. Matched events 20/20 → 0/20. Speed 1.30 → 1.30 m/s. Target metric 5.69 /s → 2.14 /s. Walking passes 20/20 → 0/20. Missed the pair screen (walking below 16/20).
- Pair 3, validation seed 8101, 10M steps per policy. Matched events 20/20 → 0/20. Speed 1.30 → 1.31 m/s. Target metric 8.08 /s → 4.47 /s. Walking passes 20/20 → 20/20. Passed the pair screen.

Other measures on the same matched starts

| Seed | Switching rate | Peak 20 ms load | Unsupported time | Weaker foot share | Events with unsupported time >10% |
|---|---:|---:|---:|---:|---:|
| 7101 | 5.69 /s → 2.14 /s | 2.17 BW → 5.57 BW | 4.7% → 14.5% | 38.4% → 46.5% | 0/20 → 0/20 |
| 8101 | 8.08 /s → 4.47 /s | 3.68 BW → 4.46 BW | 3.1% → 1.5% | 41.6% → 43.5% | 0/20 → 0/20 |

## High peak foot load · Pending

**Event** — Combined foot force above 4 body weights on a 20 ms moving average.

**Proposed change** — Increase the cost of lost contact, add a stability cost and penalize high three-tick mean foot loads.

- Pair 2, pilot seed 7102, 2M steps per policy. Matched events 20/20 → 0/20. Speed 1.31 → 1.30 m/s. Target metric 5.50 BW → 2.52 BW. Walking passes 0/20 → 20/20. Passed the pair screen.

Other measures on the same matched starts

| Seed | Switching rate | Peak 20 ms load | Unsupported time | Weaker foot share | Events with unsupported time >10% |
|---|---:|---:|---:|---:|---:|
| 7102 | 0.00 /s → 4.00 /s | 5.50 BW → 2.52 BW | 23.8% → 0.2% | 0.0% → 45.0% | 20/20 → 0/20 |

BW means body weight. The overlap counts use all matched starts in the denominator. Support switching gives an indirect signal of rapid stepping. Peak load can occur at any point in stance. These screens do not test recurrence after a later reward edit.
