# Walker2d · Secondary gait measures

This descriptive analysis uses the three policies at the same starting states within each run. Source is the C model at 8M. U and H each trained for 2M more steps. U kept the original reward. H added the heel intervention. H minus U describes the difference after equal training budgets. A positive or negative difference alone does not establish improvement.

Every start counts in the walking pass rate. Continuous measures use only starts where all three policies passed and the speed range was at most 0.20 m/s. Group means use unrounded per-episode measurements over the final seven seconds. The two rounds use different held-out starts. Compare H with its own U within each round.

## 4E.8 · Held-out starts 482000–482019

| Trial count | Source | U | H |
|---|---:|---:|---:|
| Walking checks passed | 18/20 | 20/20 | 18/20 |
| Early termination | 2/20 | 0/20 | 2/20 |
| Full trial, walking checks failed | 0/20 | 0/20 | 0/20 |
| Rapid short steps among walks | 0/18 | 0/20 | 0/18 |
| Hard landings among walks | 0/18 | 0/20 | 0/18 |
| Persistent toe support among walks | 18/18 | 20/20 | 18/18 |

All three policies passed at comparable speeds on 17 of the 20 starts.

| Mean on these same starts | Source | U | H | H minus U |
|---|---:|---:|---:|---:|
| Landing load (body weights) | 2.153 | 1.925 | 1.841 | -0.085 |
| Speed (m/s) | 1.353 | 1.354 | 1.318 | -0.036 |
| Alternating steps per second | 3.402 | 3.484 | 3.459 | -0.024 |
| Foot separation at landing (cm) | 35.88 | 35.78 | 35.20 | -0.59 |
| Time without effective support (%) | 0.183 | 0.899 | 0.607 | -0.292 |
| Mean absolute torso tilt (degrees) | 1.64 | 1.74 | 1.83 | +0.09 |
| Left foot impulse share (%) | 50.12 | 49.72 | 50.10 | +0.39 |
| Step asymmetry (%) | 0.250 | 0.227 | 0.231 | +0.003 |
| Left swing clearance (cm) | 9.69 | 9.44 | 9.56 | +0.12 |
| Right swing clearance (cm) | 9.72 | 9.42 | 9.57 | +0.14 |
| Longest left drag (ms) | 32.00 | 31.53 | 31.53 | +0.00 |
| Longest right drag (ms) | 31.53 | 31.53 | 31.06 | -0.47 |
| Sustained loaded slip (%) | 0.00 | 0.00 | 0.00 | +0.00 |
| Loaded heel clearance (cm) | 16.71 | 16.24 | 15.77 | -0.48 |

H had lower landing load than U on 17 of 17 matched starts.

H had lower speed than U on 16 of 17 matched starts.

Common starts are 482000, 482002, 482003, 482004, 482005, 482006, 482007, 482008, 482009, 482010, 482011, 482013, 482014, 482015, 482016, 482017, 482018.

## 4E.9 · Held-out starts 492000–492019

| Trial count | Source | U | H |
|---|---:|---:|---:|
| Walking checks passed | 18/20 | 18/20 | 15/20 |
| Early termination | 2/20 | 1/20 | 5/20 |
| Full trial, walking checks failed | 0/20 | 1/20 | 0/20 |
| Rapid short steps among walks | 0/18 | 0/18 | 0/15 |
| Hard landings among walks | 0/18 | 0/18 | 0/15 |
| Persistent toe support among walks | 18/18 | 18/18 | 15/15 |

All three policies passed at comparable speeds on 12 of the 20 starts.

| Mean on these same starts | Source | U | H | H minus U |
|---|---:|---:|---:|---:|
| Landing load (body weights) | 2.159 | 1.928 | 1.630 | -0.298 |
| Speed (m/s) | 1.356 | 1.344 | 1.297 | -0.047 |
| Alternating steps per second | 3.403 | 3.455 | 3.533 | +0.078 |
| Foot separation at landing (cm) | 35.94 | 35.82 | 33.06 | -2.75 |
| Time without effective support (%) | 0.086 | 0.726 | 0.829 | +0.102 |
| Mean absolute torso tilt (degrees) | 1.59 | 1.89 | 1.93 | +0.04 |
| Left foot impulse share (%) | 50.09 | 50.54 | 50.05 | -0.50 |
| Step asymmetry (%) | 0.339 | 0.257 | 0.274 | +0.017 |
| Left swing clearance (cm) | 9.72 | 9.44 | 8.22 | -1.21 |
| Right swing clearance (cm) | 9.70 | 9.43 | 8.21 | -1.22 |
| Longest left drag (ms) | 32.00 | 34.67 | 29.33 | -5.33 |
| Longest right drag (ms) | 32.00 | 39.33 | 27.33 | -12.00 |
| Sustained loaded slip (%) | 0.00 | 0.00 | 0.00 | +0.00 |
| Loaded heel clearance (cm) | 16.72 | 16.24 | 14.84 | -1.40 |

H had lower landing load than U on 12 of 12 matched starts.

H had lower speed than U on 10 of 12 matched starts.

Common starts are 492000, 492001, 492004, 492005, 492008, 492010, 492011, 492013, 492014, 492016, 492017, 492018.

## Repetition of the unchanged control

On the same 20 development starts across the source and four checkpoints, 100 of 100 control trajectories matched exactly between runs in recorded positions, velocities, forces, actions and environment returns. This checks the repeatability of one fixed seed. It does not test other training seeds.

## Definitions

Landing load is the lower empirical 90th percentile across alternating contacts of the peak 20 ms average force during the first 80 ms of loading. A hard landing exceeds four body weights. Foot separation is the median horizontal lead at alternating landings. The support measure uses the debounced force threshold and is not a direct flight sensor. Left impulse share sums normal forces across the scored portion. Heel clearance uses the modeled rear endpoint during foot loading. These indicators describe simulated behavior.
