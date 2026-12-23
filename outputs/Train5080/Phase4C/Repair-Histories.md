# Phase 4C · Reward repair histories

1 of 6 pairs checked · 2026-12-15 23:16 UTC

Read each arrow from the baseline (R0) to the proposed repair (R1). The targets were selected after examining Phase 4 data. Each candidate needs two passing 10M validation pairs. Pilot outcomes stay separate.

## Rapid support switching · Pending

**Event** — More than 5 support switches per second.

**Proposed change** — Reward alternating forward landings after a lifted swing and similar consecutive step lengths. Penalize persistent lead bias, unstable motion and high smoothed load. Also penalize very high relative foot speed.

- Pair 1, pilot seed 7201, 2M steps per policy. Matched events —. Speed — → — m/s. Target metric — → —. Walking passes 0/20 → 0/20. Missed the pair screen (no valid matches).

Other measures on the same matched starts

| Seed | Switching rate | Peak 20 ms load | Unsupported time | Weaker foot share | Events with unsupported time >10% |
|---|---:|---:|---:|---:|---:|
| 7201 | — → — | — → — | — → — | — → — | — |

## High peak foot load · Pending

**Event** — Combined foot force above 4 body weights on a 20 ms moving average.

**Proposed change** — Reward alternating forward landings after a lifted swing and similar consecutive step lengths. Penalize persistent lead bias, unstable motion and high smoothed load. Give the high load penalty additional weight.

Waiting for the first scored pair.

BW means body weight. The overlap counts use all matched starts in the denominator. Support switching gives an indirect signal of rapid stepping. Peak load can occur at any point in stance. These screens do not test recurrence after a later reward edit.
