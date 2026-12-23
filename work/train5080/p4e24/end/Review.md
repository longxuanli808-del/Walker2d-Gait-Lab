# Walker2d · Phase 4E.24 · Development screen

Completed 16 fits and 64,000,000 transitions in 0:51:25. The numerical audit checked every saved model and normalization hash, optimizer totals, initial weights, first rollout, and endpoint trajectory scores.

Both arms require 16 valid walks in 20 starts and at least ten matched starts within 0.20 m/s. The target is the number of affected walks among matches for Rapid and Toe and the mean unsupported fraction for Flight. Other behaviors are reported separately.

| Seed | Track | Comparison | Walks /20 | Pairs | Target | Decision |
|---:|---|---|---:|---:|---:|---|
| 2410101 | Rapid | R0 → R3 | 19 → 17 | 16 | 0->0 /16 | no baseline |
| 2430101 | Flight | F0 → F1 | 0 → 20 | 0 | - | gait failed |
| 2420101 | Toe | T0 → T2 | 15 → 20 | 15 | 0->0 /15 | gait failed |
| 2410101 | Rapid | RB → R3 | 0 → 17 | 0 | - | gait failed |
| 2430101 | Flight | F0 → F2 | 0 → 20 | 0 | - | gait failed |
| 2411101 | Rapid | R0 → R3 | 20 → 2 | 2 | 2->0 /2 | gait failed |
| 2421101 | Toe | T0 → T2 | 0 → 0 | 0 | - | gait failed |
| 2411101 | Rapid | RB → R3 | 5 → 2 | 0 | - | gait failed |
| 2431101 | Flight | F0 → F1 | 19 → 0 | 0 | - | gait failed |
| 2431101 | Flight | F0 → F2 | 19 → 19 | 18 | 4.4%->0.0% | low baseline |

## Locked choices

Rapid uses R0 and R3. Toe uses T0 and T2. Flight uses F0 and F2. All screening fits remain visible. The selected contrasts proceed to fresh seeds even when screening is inconclusive. Selection is not evidence of success.

[Run lock](lock.json) · [All comparisons and secondary measures](results.json) · [Protocol](../../training/p4e24/Protocol.md)

This run stops at numerical assessment. Independent video review and later recurrence tests remain separate.
