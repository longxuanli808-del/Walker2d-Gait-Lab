# Walker2d · Heel lowering and gait changes

Phase 4E.12 · Training seed 47401 · Supplementary analysis

The source is the V3 policy at +18M from Phase 4E.11. H returned to the original H reward. V4 adjusted the rewards for starting to walk and for knee and ankle posture. +26M includes the additional 8M steps. The held-out starts are new for all three policies. Development results describe intermediate checkpoints.

Each foot cell shows **lowered stances / usable stances · lowest / median sustained height in cm**. The last column pools stances across both feet. A dash means no qualifying walks. Early trials ended before eight seconds. Other trials completed eight seconds but missed at least one walking check. Both counts remain in the 20 starts.

For each complete stance in the last seven seconds, consider consecutive samples at 125 Hz with at least 5% body weight on the foot at both samples. Take the larger height in each pair and then the smallest of those values. A stance counts as lowered at **2 cm or less**. Stances without such a loaded pair are excluded. Only passing walks contribute stances. Each stance counts once, so longer sequences can contribute more observations.

## Held-out starts 540000–540019

| Model | Walks | Early | Other | Left | Right | Both feet |
|---|---:|---:|---:|---:|---:|---:|
| Source +18M | 19/20 | 1 | 0 | 0/185 · 2.41 / 3.14 | 0/188 · 2.02 / 3.20 | 0/373 · 2.02 / 3.16 |
| H +26M | 11/20 | 9 | 0 | 0/110 · 2.36 / 3.21 | 0/110 · 2.34 / 3.19 | 0/220 · 2.34 / 3.20 |
| V4 +26M | 16/20 | 4 | 0 | 138/169 · 0.57 / 1.56 | 136/165 · 0.64 / 1.60 | 274/334 · 0.57 / 1.59 |

## Change on the same held-out starts

All three policies passed at comparable speeds on **7/20** starts. A match requires the same initial state and a speed range no greater than 0.20 m/s. Each walk contributes equally to these averages. Changes use unrounded measurements. For percentages, changes are in percentage points.

| Measure | Source +18M | H +26M | V4 +26M | H change | V4 change | V4 minus H at +26M |
|---|---:|---:|---:|---:|---:|---:|
| Loaded heel clearance (cm) | 6.10 | 5.56 | 5.32 | -0.54 | -0.78 | -0.24 |
| Sustained heel level (cm) | 3.12 | 3.19 | 1.57 | +0.06 | -1.55 | -1.61 |
| Foot pitch (degrees) | 19.72 | 17.89 | 16.81 | -1.83 | -2.90 | -1.07 |
| Knee angle magnitude (degrees) | 2.69 | 4.74 | 3.30 | +2.05 | +0.61 | -1.43 |
| Ankle angle magnitude (degrees) | 10.61 | 6.37 | 7.23 | -4.24 | -3.38 | +0.86 |
| Shin deviation from vertical (degrees) | 9.76 | 11.13 | 9.76 | +1.37 | +0.00 | -1.36 |
| Speed (m/s) | 1.252 | 1.331 | 1.379 | +0.080 | +0.127 | +0.047 |
| Alternating steps per second | 2.914 | 3.082 | 2.987 | +0.168 | +0.073 | -0.095 |
| Foot separation at landing (cm) | 42.08 | 41.49 | 45.10 | -0.59 | +3.02 | +3.61 |
| Landing load (body weights) | 0.440 | 0.351 | 0.354 | -0.089 | -0.086 | +0.003 |
| Time without effective support (%) | 1.27 | 3.59 | 2.20 | +2.32 | +0.93 | -1.39 |
| Mean absolute torso tilt (degrees) | 2.71 | 2.20 | 3.53 | -0.51 | +0.82 | +1.33 |
| Left foot impulse share (%) | 50.54 | 50.48 | 49.82 | -0.06 | -0.72 | -0.66 |
| Step asymmetry (%) | 0.95 | 0.31 | 0.49 | -0.64 | -0.46 | +0.18 |
| Left swing clearance (cm) | 8.39 | 11.58 | 11.44 | +3.19 | +3.06 | -0.14 |
| Right swing clearance (cm) | 8.36 | 11.62 | 11.49 | +3.26 | +3.12 | -0.13 |
| Longest left drag (ms) | 52.57 | 50.29 | 76.57 | -2.29 | +24.00 | +26.29 |
| Longest right drag (ms) | 54.86 | 54.86 | 78.86 | +0.00 | +24.00 | +24.00 |
| Sustained loaded slip (%) | 0.00 | 0.00 | 0.00 | +0.00 | +0.00 | +0.00 |

Common starts are 540000, 540005, 540008, 540009, 540010, 540016, 540017.

Each comparison below uses a separate set of paired walks at similar speeds. The subsets may differ. Small subsets may exclude the hardest starts.

| Branch | Matches | Sustained heel level (cm) | Knee magnitude (°) | Ankle magnitude (°) | Speed (m/s) | Steps/s | Landing load (body weights) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Source to H | 10/20 | +0.078 | +2.033 | -4.160 | +0.081 | +0.169 | -0.074 |
| Source to V4 | 16/20 | -1.562 | +0.600 | -3.353 | +0.125 | +0.070 | -0.101 |
| H to V4 | 7/20 | -1.615 | -1.432 | +0.858 | +0.047 | -0.095 | +0.003 |

These changes subtract the first policy from the second. For H to V4, both policies were evaluated at +26M.

## Development starts 481000–481019

| Model | Walks | Early | Other | Left | Right | Both feet |
|---|---:|---:|---:|---:|---:|---:|
| Source +18M | 13/20 | 7 | 0 | 0/127 · 2.47 / 3.20 | 0/129 · 2.60 / 3.21 | 0/256 · 2.47 / 3.21 |
| H +20M | 11/20 | 9 | 0 | 4/114 · -0.14 / 3.03 | 3/113 · -1.01 / 3.11 | 7/227 · -1.01 / 3.04 |
| V4 +20M | 17/20 | 3 | 0 | 14/173 · -1.04 / 2.78 | 13/171 · -0.27 / 2.72 | 27/344 · -1.04 / 2.75 |
| H +22M | 14/20 | 6 | 0 | 0/143 · 2.08 / 2.63 | 0/141 · 2.02 / 2.74 | 0/284 · 2.02 / 2.71 |
| V4 +22M | 14/20 | 5 | 1 | 57/165 · -1.19 / 2.41 | 56/165 · -0.82 / 2.42 | 113/330 · -1.19 / 2.42 |
| H +24M | 18/20 | 2 | 0 | 0/182 · 2.18 / 3.23 | 0/181 · 2.16 / 3.27 | 0/363 · 2.16 / 3.25 |
| V4 +24M | 13/20 | 7 | 0 | 61/156 · -0.82 / 2.22 | 54/156 · -1.03 / 2.30 | 115/312 · -1.03 / 2.26 |
| H +26M | 12/20 | 8 | 0 | 0/123 · 2.18 / 3.19 | 0/120 · 2.31 / 3.21 | 0/243 · 2.18 / 3.20 |
| V4 +26M | 16/20 | 4 | 0 | 135/162 · -0.51 / 1.54 | 137/172 · -0.05 / 1.64 | 272/334 · -0.51 / 1.60 |

## Interpretation

Heel height uses the bottom of the rear endpoint of the simulated foot capsule. The load signal covers the entire foot and cannot establish heel pressure. Evaluation traces cannot determine how often training awarded a bonus. Persistent toe support is assessed per walk when either foot misses lowering on at least 80% of usable stances. Pooled counts alone cannot decide whether the repair passed.

Knee and ankle magnitudes use the absolute angles of the simulated hinges relative to their neutral positions. The shin measure gives absolute deviation from vertical. Foot pitch retains its sign. Each angle uses the median across loaded samples of both legs in one walk. Smaller joint angles alone do not establish a healthier gait.

In the change tables, sustained heel level is the within-walk median of stance levels across both feet. Loaded heel clearance instead takes the median across all loaded foot samples. Landing load uses the lower empirical 90th percentile of peak 20 ms averages during the first 80 ms after alternating touchdowns. These are descriptive results for one training seed. Repeated stances are not independent runs.
