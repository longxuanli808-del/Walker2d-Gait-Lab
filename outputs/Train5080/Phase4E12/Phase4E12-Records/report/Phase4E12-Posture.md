# How torso height limits heel lowering

Phase 4E.12 · Supplementary analysis of completed walking trials

The foot model allows a simple check. Even with the leg vertical, the lowest heel height is the torso reference height minus 121 cm. The heel cannot be within 2 cm of the floor unless the reference point is at most 123 cm high. This is a geometric bound. It assumes no change to the observed torso height.

## Three possible outcomes in a complete stance

1. **Too high.** At the observed torso heights, even a straight vertical leg could not bring the heel to 2 cm for two consecutive loaded samples.
2. **Height allowed.** The height bound allowed a low pair, but the joint posture did not produce one.
3. **Lowered.** The observed heel reached 2 cm or lower on both samples of a loaded pair.

The three columns sum to all usable stances. A stance has at least one pair of consecutive samples loaded to 5% body weight or more. Joint and balance limits may prevent reaching the geometric bound. The screen for the whole walk still considers each foot separately.

The early and later columns count the loaded foot samples ending low pairs divided by all loaded foot samples. The first second is excluded from formal scoring. A pair cannot straddle the boundary in this timing check. The torso minimum and stance results cover seconds 1–8. Each row uses only passing walks at that checkpoint.

## Held-out trials

| Model | Walks | First second | Next 7 seconds | Lowest loaded torso (cm) | Stances | Too high | Height allowed | Lowered | Lowest / median sustained heel (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source +18M | 19/20 | 2,058/2,977 | 0/16,812 | 119.78 | 373 | 23 | 350 | 0 | 2.02 / 3.16 |
| H +26M | 11/20 | 1,412/1,821 | 0/9,682 | 120.13 | 220 | 0 | 220 | 0 | 2.34 / 3.20 |
| V4 +26M | 16/20 | 2,220/2,743 | 1,611/13,998 | 115.73 | 334 | 19 | 41 | 274 | 0.57 / 1.59 |

## Development trials

| Model | Walks | First second | Next 7 seconds | Lowest loaded torso (cm) | Stances | Too high | Height allowed | Lowered | Lowest / median sustained heel (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source +18M | 13/20 | 1,313/1,977 | 0/11,517 | 120.15 | 256 | 15 | 241 | 0 | 2.47 / 3.21 |
| H +20M | 11/20 | 1,273/1,768 | 24/9,417 | 118.63 | 227 | 18 | 202 | 7 | -1.01 / 3.04 |
| V4 +20M | 17/20 | 1,774/2,605 | 136/15,075 | 117.31 | 344 | 25 | 292 | 27 | -1.04 / 2.75 |
| H +22M | 14/20 | 1,531/2,190 | 0/12,251 | 119.96 | 284 | 5 | 279 | 0 | 2.02 / 2.71 |
| V4 +22M | 14/20 | 1,552/2,185 | 458/12,407 | 117.59 | 330 | 41 | 176 | 113 | -1.19 / 2.42 |
| H +24M | 18/20 | 2,084/2,914 | 0/15,678 | 120.14 | 363 | 3 | 360 | 0 | 2.16 / 3.25 |
| V4 +24M | 13/20 | 1,498/2,074 | 467/11,495 | 118.29 | 312 | 32 | 165 | 115 | -1.03 / 2.26 |
| H +26M | 12/20 | 1,541/1,987 | 0/10,528 | 120.27 | 243 | 3 | 240 | 0 | 2.18 / 3.20 |
| V4 +26M | 16/20 | 1,960/2,578 | 1,526/13,941 | 118.93 | 334 | 14 | 48 | 272 | -0.51 / 1.60 |

## First 1,000 ticks of training

Both groups trained in 128 parallel environments. Each of the first 20 updates captured 50 ticks per environment. This table uses the final physics substep as in training. The evaluation tables above use the first substep. The numbers describe different sampling times and action sequences. They cannot be used interchangeably.

| Arm | Ticks 1–100 | Ticks 101–150 | Ticks 151–1,000 | Early terminations |
|---|---:|---:|---:|---:|
| H | 11,941/16,146 | 85/6,493 | 1,729/108,399 | 14 |
| V4 | 11,935/16,134 | 87/6,452 | 1,592/108,421 | 15 |

These checks describe posture at the observed checkpoints. They do not identify which component of the new reward caused a change.
