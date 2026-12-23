# Walker2d · Heel lowering and gait changes

Phase 4E.11 · Training seed 47401 · Supplementary analysis

Source is the archived H policy at +10M. H kept its previous heel reward. V3 received a staged heel reward. +18M includes the additional 8M steps. The held-out starts are new for all three policies. Development results describe intermediate checkpoints.

Each foot cell shows **lowered stances / usable stances · lowest / median sustained height in cm**. The last column pools stances across both feet. A dash means no qualifying walks. Early trials ended before eight seconds. Other trials completed eight seconds but missed at least one walking check. Both counts remain in the 20 starts.

For each complete stance in the last seven seconds, consider consecutive samples at 125 Hz with at least 5% body weight on the foot at both samples. Take the larger height in each pair and then the smallest of those values. A stance counts as lowered at **2 cm or less**. Stances without such a loaded pair are excluded. Only passing walks contribute stances. Each stance counts once, so longer sequences can contribute more observations.

## Held-out starts 530000–530019

| Model | Walks | Early | Other | Left | Right | Both feet |
|---|---:|---:|---:|---:|---:|---:|
| Source +10M | 20/20 | 0 | 0 | 0/226 · 10.42 / 10.93 | 0/228 · 10.44 / 10.95 | 0/454 · 10.42 / 10.94 |
| H +18M | 18/20 | 2 | 0 | 0/182 · 6.50 / 7.14 | 0/180 · 6.44 / 7.17 | 0/362 · 6.44 / 7.16 |
| V3 +18M | 14/20 | 6 | 0 | 0/139 · 2.44 / 3.27 | 0/136 · 2.31 / 3.23 | 0/275 · 2.31 / 3.25 |

## Change on the same held-out starts

All three policies passed at comparable speeds on **14/20** starts. A match requires the same initial state and a speed range no greater than 0.20 m/s. Each walk contributes equally to these averages. Changes use unrounded measurements. For percentages, changes are in percentage points.

| Measure | Source +10M | H +18M | V3 +18M | H change | V3 change | V3 minus H at +18M |
|---|---:|---:|---:|---:|---:|---:|
| Loaded heel clearance (cm) | 12.40 | 9.12 | 6.17 | -3.29 | -6.24 | -2.95 |
| Sustained heel level (cm) | 10.95 | 7.15 | 3.22 | -3.80 | -7.73 | -3.93 |
| Speed (m/s) | 1.288 | 1.289 | 1.251 | +0.001 | -0.037 | -0.038 |
| Alternating steps per second | 3.270 | 3.014 | 2.916 | -0.257 | -0.355 | -0.098 |
| Foot separation at landing (cm) | 37.57 | 42.22 | 41.78 | +4.65 | +4.21 | -0.44 |
| Landing load (body weights) | 1.293 | 0.801 | 0.435 | -0.492 | -0.858 | -0.366 |
| Time without effective support (%) | 4.37 | 4.36 | 1.10 | -0.01 | -3.27 | -3.26 |
| Mean absolute torso tilt (degrees) | 1.36 | 2.25 | 2.64 | +0.89 | +1.28 | +0.39 |
| Left foot impulse share (%) | 49.70 | 49.68 | 49.34 | -0.03 | -0.36 | -0.34 |
| Step asymmetry (%) | 0.40 | 0.79 | 0.65 | +0.39 | +0.25 | -0.14 |
| Left swing clearance (cm) | 10.06 | 8.25 | 8.29 | -1.81 | -1.77 | +0.04 |
| Right swing clearance (cm) | 10.05 | 8.21 | 8.36 | -1.83 | -1.68 | +0.15 |
| Longest left drag (ms) | 24.00 | 23.43 | 47.43 | -0.57 | +23.43 | +24.00 |
| Longest right drag (ms) | 24.00 | 22.86 | 52.00 | -1.14 | +28.00 | +29.14 |
| Sustained loaded slip (%) | 0.00 | 0.00 | 0.00 | +0.00 | +0.00 | +0.00 |

Common starts are 530000, 530001, 530005, 530006, 530007, 530008, 530009, 530011, 530012, 530013, 530014, 530015, 530017, 530018.

Each comparison below uses a separate set of paired walks at similar speeds. The subsets may differ. Small subsets may exclude the hardest starts.

| Branch | Matches | Heel level change (cm) | Speed change (m/s) | Steps/s change | Landing load change (body weights) |
|---|---:|---:|---:|---:|---:|
| Source to H | 18/20 | -3.790 | +0.001 | -0.258 | -0.500 |
| Source to V3 | 14/20 | -7.730 | -0.037 | -0.355 | -0.858 |
| H to V3 | 14/20 | -3.933 | -0.038 | -0.098 | -0.366 |

## Development starts 481000–481019

| Model | Walks | Early | Other | Left | Right | Both feet |
|---|---:|---:|---:|---:|---:|---:|
| Source +10M | 20/20 | 0 | 0 | 0/227 · 10.42 / 10.94 | 0/226 · 10.41 / 10.95 | 0/453 · 10.41 / 10.94 |
| H +12M | 13/20 | 6 | 1 | 0/137 · 9.56 / 10.21 | 0/137 · 9.41 / 10.21 | 0/274 · 9.41 / 10.21 |
| V3 +12M | 18/20 | 2 | 0 | 0/188 · 8.81 / 9.20 | 0/191 · 8.73 / 9.17 | 0/379 · 8.73 / 9.19 |
| H +14M | 16/20 | 4 | 0 | 0/170 · 6.86 / 9.43 | 0/173 · 8.80 / 9.47 | 0/343 · 6.86 / 9.44 |
| V3 +14M | 17/20 | 3 | 0 | 0/175 · 5.61 / 7.21 | 0/174 · 5.84 / 7.20 | 0/349 · 5.61 / 7.20 |
| H +16M | 20/20 | 0 | 0 | 0/201 · 7.29 / 8.12 | 0/200 · 7.41 / 8.07 | 0/401 · 7.29 / 8.09 |
| V3 +16M | 16/20 | 4 | 0 | 0/161 · 4.63 / 5.44 | 0/163 · 4.60 / 5.52 | 0/324 · 4.60 / 5.48 |
| H +18M | 19/20 | 1 | 0 | 0/192 · 6.38 / 7.15 | 0/190 · 6.52 / 7.17 | 0/382 · 6.38 / 7.16 |
| V3 +18M | 13/20 | 7 | 0 | 0/127 · 2.47 / 3.20 | 0/129 · 2.60 / 3.21 | 0/256 · 2.47 / 3.21 |

## Interpretation

Heel height uses the bottom of the rear endpoint of the simulated foot capsule. The load signal covers the entire foot and cannot establish heel pressure. Evaluation traces cannot determine how often training awarded a bonus. Persistent toe support is assessed per walk when either foot misses lowering on at least 80% of usable stances. Pooled counts alone cannot decide whether the repair passed.

In the change tables, sustained heel level is the within-walk median of stance levels across both feet. Loaded heel clearance instead takes the median across all loaded foot samples. Landing load uses the lower empirical 90th percentile of peak 20 ms averages during the first 80 ms after alternating touchdowns. These are descriptive results for one training seed. Repeated stances are not independent runs.
