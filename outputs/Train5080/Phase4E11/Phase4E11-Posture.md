# How torso height limits heel lowering

Phase 4E.11 · Supplementary analysis of completed walking trials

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
| Source +10M | 20/20 | 1,924/2,897 | 0/17,177 | 128.22 | 454 | 454 | 0 | 0 | 10.42 / 10.94 |
| H +18M | 18/20 | 1,971/2,817 | 0/15,657 | 124.18 | 362 | 362 | 0 | 0 | 6.44 / 7.16 |
| V3 +18M | 14/20 | 1,513/2,218 | 0/12,404 | 119.91 | 275 | 17 | 258 | 0 | 2.31 / 3.25 |

## Development trials

| Model | Walks | First second | Next 7 seconds | Lowest loaded torso (cm) | Stances | Too high | Height allowed | Lowered | Lowest / median sustained heel (cm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source +10M | 20/20 | 1,905/2,892 | 0/17,167 | 128.15 | 453 | 453 | 0 | 0 | 10.41 / 10.94 |
| H +12M | 13/20 | 1,160/1,870 | 0/11,280 | 127.30 | 274 | 274 | 0 | 0 | 9.41 / 10.21 |
| V3 +12M | 18/20 | 1,977/2,809 | 0/15,979 | 126.33 | 379 | 379 | 0 | 0 | 8.73 / 9.19 |
| H +14M | 16/20 | 1,533/2,363 | 0/13,817 | 126.52 | 343 | 343 | 0 | 0 | 6.86 / 9.44 |
| V3 +14M | 17/20 | 1,602/2,497 | 0/15,107 | 123.88 | 349 | 349 | 0 | 0 | 5.61 / 7.20 |
| H +16M | 20/20 | 2,080/3,052 | 0/16,986 | 125.13 | 401 | 401 | 0 | 0 | 7.29 / 8.09 |
| V3 +16M | 16/20 | 1,385/2,262 | 0/14,305 | 122.62 | 324 | 254 | 70 | 0 | 4.60 / 5.48 |
| H +18M | 19/20 | 2,064/2,917 | 0/16,549 | 124.17 | 382 | 382 | 0 | 0 | 6.38 / 7.16 |
| V3 +18M | 13/20 | 1,313/1,977 | 0/11,517 | 120.15 | 256 | 15 | 241 | 0 | 2.47 / 3.21 |

## First 1,000 ticks of training

Both groups trained in 128 parallel environments. Each of the first 20 updates captured 50 ticks per environment. This table uses the final physics substep as in training. The evaluation tables above use the first substep. The numbers describe different sampling times and action sequences. They cannot be used interchangeably.

| Arm | Ticks 1–100 | Ticks 101–150 | Ticks 151–1,000 | Early terminations |
|---|---:|---:|---:|---:|
| H | 12,287/16,144 | 0/5,865 | 0/107,469 | 0 |
| V3 | 12,266/16,118 | 0/5,870 | 0/107,576 | 0 |

These checks describe posture at the observed checkpoints. They do not identify which component of the staged reward caused a change.
