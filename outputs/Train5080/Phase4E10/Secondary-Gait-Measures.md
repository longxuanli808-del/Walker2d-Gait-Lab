# Walker2d · Heel lowering and gait changes

Phase 4E.10 · Training seed 47401 · Supplementary analysis

Source is C at 8M. U kept its reward and H added the heel term. +2M marks the start of the extension. +10M includes the additional 8M steps. The held-out starts are new for all five policies. Development results describe intermediate checkpoints.

Each foot cell shows **lowered stances / usable stances · lowest / median sustained height in cm**. Both feet pools the individual stances. A dash means no qualifying walks. Early trials ended before completing the task. Other trials completed eight seconds but missed at least one walking check. Both counts remain in the 20 starts.

For each complete stance in the last seven seconds, consider consecutive samples at 125 Hz with at least 5% body weight on the foot at both samples. Take the larger height in each pair and then the smallest of those values. A stance counts as lowered at **2 cm or less**. Stances without such a loaded pair are excluded. Only passing walks contribute stances. Each stance counts once, so longer sequences can contribute more observations.

## Held-out starts 510000–510019

| Model | Walks | Early | Other | Left | Right | Both feet |
|---|---:|---:|---:|---:|---:|---:|
| Source +0 | 19/20 | 1 | 0 | 0/218 · 9.16 / 14.07 | 0/215 · 10.29 / 14.07 | 0/433 · 9.16 / 14.07 |
| U +2M | 18/20 | 2 | 0 | 2/215 · -1.42 / 14.28 | 3/216 · 0.48 / 14.28 | 5/431 · -1.42 / 14.28 |
| H +2M | 17/20 | 3 | 0 | 0/202 · 12.42 / 13.05 | 0/204 · 12.44 / 13.06 | 0/406 · 12.42 / 13.05 |
| U +10M | 14/20 | 6 | 0 | 0/165 · 11.31 / 13.80 | 0/160 · 12.24 / 13.80 | 0/325 · 11.31 / 13.80 |
| H +10M | 18/20 | 2 | 0 | 0/207 · 10.07 / 10.93 | 0/204 · 10.24 / 10.94 | 0/411 · 10.07 / 10.93 |

## Change on the same held-out starts

All five policies passed at comparable speeds on **11/20** starts. A match requires the same initial state and a speed range no greater than 0.20 m/s. Each walk contributes equally to these averages. Changes use unrounded measurements. For percentages, changes are in percentage points.

| Measure | Source | U +2M | H +2M | U +10M | H +10M | U change | H change | H minus U at +10M |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Loaded heel clearance (cm) | 16.71 | 16.24 | 14.86 | 15.66 | 12.39 | -0.58 | -2.47 | -3.27 |
| Sustained heel level (cm) | 14.07 | 14.29 | 13.04 | 13.80 | 10.96 | -0.49 | -2.09 | -2.84 |
| Speed (m/s) | 1.354 | 1.355 | 1.294 | 1.355 | 1.286 | -0.000 | -0.008 | -0.068 |
| Alternating steps per second | 3.401 | 3.463 | 3.522 | 3.449 | 3.271 | -0.015 | -0.251 | -0.178 |
| Foot separation at landing (cm) | 35.89 | 35.76 | 33.19 | 37.05 | 37.50 | +1.30 | +4.31 | +0.45 |
| Landing load (body weights) | 2.155 | 1.923 | 1.639 | 1.790 | 1.273 | -0.133 | -0.365 | -0.517 |
| Time without effective support (%) | 0.17 | 0.83 | 1.06 | 0.10 | 4.35 | -0.73 | +3.29 | +4.25 |
| Mean absolute torso tilt (degrees) | 1.62 | 1.76 | 1.96 | 1.71 | 1.36 | -0.05 | -0.61 | -0.36 |
| Left foot impulse share (%) | 50.09 | 49.75 | 50.36 | 49.91 | 50.24 | +0.16 | -0.12 | +0.32 |
| Step asymmetry (%) | 0.31 | 0.19 | 0.35 | 0.21 | 0.23 | +0.02 | -0.12 | +0.02 |
| Left swing clearance (cm) | 9.71 | 9.44 | 8.24 | 9.73 | 10.04 | +0.30 | +1.81 | +0.31 |
| Right swing clearance (cm) | 9.71 | 9.44 | 8.24 | 9.75 | 10.03 | +0.31 | +1.79 | +0.28 |
| Longest left drag (ms) | 32.00 | 32.73 | 27.64 | 32.00 | 24.00 | -0.73 | -3.64 | -8.00 |
| Longest right drag (ms) | 32.00 | 32.00 | 30.55 | 32.00 | 24.00 | +0.00 | -6.55 | -8.00 |
| Sustained loaded slip (%) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | +0.00 | +0.00 | +0.00 |

Common starts are 510000, 510001, 510002, 510004, 510005, 510007, 510008, 510010, 510013, 510018, 510019.

Within each branch the following comparison uses its own matched +2M and +10M walks. The two subsets may differ. Small subsets may exclude the hardest starts.

| Branch | Matches | Heel level change (cm) | Speed change (m/s) | Steps/s change | Landing load change (body weights) |
|---|---:|---:|---:|---:|---:|
| U | 13/20 | -0.482 | +0.006 | -0.008 | -0.133 |
| H | 16/20 | -2.104 | -0.009 | -0.253 | -0.362 |

## Development starts 481000–481019

| Model | Walks | Early | Other | Left | Right | Both feet |
|---|---:|---:|---:|---:|---:|---:|
| Source +0 | 17/20 | 3 | 0 | 0/196 · 8.03 / 14.07 | 0/193 · 8.97 / 14.07 | 0/389 · 8.03 / 14.07 |
| U +2M | 19/20 | 1 | 0 | 1/225 · -1.50 / 14.28 | 2/225 · 0.42 / 14.27 | 3/450 · -1.50 / 14.28 |
| H +2M | 15/20 | 5 | 0 | 0/177 · 12.72 / 13.06 | 0/178 · 12.41 / 13.06 | 0/355 · 12.41 / 13.06 |
| U +4M | 19/20 | 1 | 0 | 0/226 · 9.96 / 14.01 | 0/228 · 9.90 / 14.02 | 0/454 · 9.90 / 14.02 |
| H +4M | 17/20 | 3 | 0 | 0/194 · 10.86 / 12.57 | 0/195 · 10.71 / 12.57 | 0/389 · 10.71 / 12.57 |
| U +6M | 18/20 | 2 | 0 | 0/215 · 9.73 / 14.02 | 0/213 · 9.93 / 14.03 | 0/428 · 9.73 / 14.03 |
| H +6M | 20/20 | 0 | 0 | 0/219 · 11.32 / 12.00 | 0/222 · 11.32 / 12.02 | 0/441 · 11.32 / 12.01 |
| U +8M | 18/20 | 2 | 0 | 0/219 · 13.25 / 13.82 | 0/216 · 11.58 / 13.81 | 0/435 · 11.58 / 13.82 |
| H +8M | 19/20 | 1 | 0 | 0/211 · 11.17 / 11.68 | 0/212 · 11.06 / 11.68 | 0/423 · 11.06 / 11.68 |
| U +10M | 16/20 | 4 | 0 | 0/187 · 13.67 / 13.80 | 0/184 · 13.63 / 13.81 | 0/371 · 13.63 / 13.81 |
| H +10M | 20/20 | 0 | 0 | 0/227 · 10.42 / 10.94 | 0/226 · 10.41 / 10.95 | 0/453 · 10.41 / 10.94 |

## Interpretation

Heel height uses the bottom of the rear endpoint of the simulated foot capsule. The load signal covers the entire foot and cannot establish heel pressure. Evaluation traces cannot determine how often training awarded a bonus. Persistent toe support is assessed per walk when either foot misses lowering on at least 80% of usable stances. Pooled counts alone cannot decide whether the repair passed.

In the change tables, sustained heel level is the within-walk median of stance levels across both feet. Loaded heel clearance instead takes the median across all loaded foot samples. Landing load uses the lower empirical 90th percentile of peak 20 ms averages during the first 80 ms after alternating touchdowns. These are descriptive results for one training seed. Repeated stances are not independent runs.
