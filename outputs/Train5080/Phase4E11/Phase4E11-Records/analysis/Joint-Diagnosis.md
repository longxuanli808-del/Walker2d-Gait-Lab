# Walker2d · Why the trained walker stays on its toes

Phase 4E.11 · Pre-training posture diagnosis · Training seed 47401

**The torso stayed too high to permit a 2 cm heel clearance.** The H +10M walker passed 18 of 20 trials. Across 15,431 loaded foot samples in those walks, its lowest torso root was 128.37 cm above the floor. At that height even a fully vertical leg leaves at least 7.37 cm under the heel. Across 411 complete usable stances the closest sustained clearance was 10.07 cm.

A reward for lowering the heel by changing the ankle angle alone could miss the root-height constraint. Test gradual lowering of the torso under support together with lower toe-down pitch. Preserve speed, trunk orientation, side-to-side alternation, step length and support checks. A lower torso alone cannot establish a correction.

## Geometry and observed loading

For upright torso angle T, thigh angle A and shin angle B relative to vertical, the modeled rear clearance in centimetres is

`heel = root_z − 20 cos(T) − 45 cos(A) − 50 cos(B) − 6 ≥ root_z − 121`

The root is the torso reference point. A heel height of 2 cm or less requires a root at or below 123 cm. The posture may still prevent lowering when this necessary condition holds. The ankle rotates the foot around the rear endpoint. At a fixed root and fixed upper-leg and lower-leg orientations it changes toe pitch without moving that endpoint. Ground contact can couple the angles and root height over time.

| Model | Walks | Root range under load (cm) | Foot samples at root ≤123 cm | Lowered stances | Lowest / median sustained height (cm) |
|---|---:|---:|---:|---:|---:|
| C | 19/20 | 120.20–136.91 | 11/16,851 | 0/433 | 9.16 / 14.07 |
| U +2M | 18/20 | 117.91–136.88 | 87/15,837 | 5/431 | -1.42 / 14.28 |
| H +2M | 17/20 | 129.66–136.51 | 0/15,034 | 0/406 | 12.42 / 13.05 |
| U +10M | 14/20 | 130.05–136.70 | 0/12,478 | 0/325 | 11.31 / 13.80 |
| H +10M | 18/20 | 128.37–136.26 | 0/15,431 | 0/411 | 10.07 / 10.93 |
| B 6M | 20/20 | 109.69–114.43 | 17,338/17,338 | 610/610 | -1.29 / -1.03 |

C is the shared policy at 8M. U kept the C reward. H added the heel term. Added steps count from C. These five policies use the prior Phase 4E.10 evaluation starts 510000–510019. The B 6M row is a historical posture reference from Phase 4E.7 cadence0, evaluated on different starts 460000–460019. It shows that heel lowering is feasible in this simulator. Its measurements do not estimate the reward effect. Negative heights reflect simulated contact penetration.

## Joint angles at each stance’s best sustained heel position

The five policies passed at comparable speeds on the same 11 starts. The speed range within each start was at most 0.20 m/s. Values below first average the complete stances of a trial across both feet, then give each matched trial equal weight. The historical reference uses its own 20 walks.

All angles use the signed model coordinates in degrees. Positive foot pitch points the toes down. With Hip, Knee and Ankle denoting relative joint angles, A = T − Hip, B = A − Knee, and foot pitch = T − Hip − Knee − Ankle.

| Model | Torso | Hip | Knee | Ankle | Foot pitch |
|---|---:|---:|---:|---:|---:|
| C | +0.68° | +2.74° | +1.60° | -57.99° | +54.33° |
| U +2M | +0.46° | +2.56° | +1.06° | -56.82° | +53.67° |
| H +2M | +1.21° | +2.74° | +1.62° | -50.07° | +46.91° |
| U +10M | -0.10° | +2.76° | +1.67° | -57.77° | +53.24° |
| H +10M | -0.72° | +2.31° | +1.26° | -43.38° | +39.09° |
| B 6M | -5.38° | +1.08° | -37.12° | +25.35° | +5.32° |

Between H +2M and H +10M, toe-down pitch changed by **-7.82°**. The signed contributions were torso -1.93°, hip +0.43°, knee +0.36° and ankle -6.68°. These values describe geometry at each stance’s limiting sample. They cannot establish which reward or joint caused the change.

## Decomposition of sustained heel clearance

Each angle adds a height cost equal to the relevant segment length times (1 − cosine of the angle). The first four numeric columns sum to the final clearance, apart from rounding. The ankle has no direct height term at fixed upstream pose.

| Model | Root minus 121 (cm) | Torso cost | Thigh cost | Shin cost | Heel (cm) |
|---|---:|---:|---:|---:|---:|
| C | 13.861 | 0.002 | 0.030 | 0.105 | 13.998 |
| U +2M | 13.817 | 0.005 | 0.063 | 0.251 | 14.137 |
| H +2M | 12.939 | 0.005 | 0.018 | 0.078 | 13.041 |
| U +10M | 13.565 | 0.001 | 0.058 | 0.159 | 13.782 |
| H +10M | 10.665 | 0.002 | 0.112 | 0.286 | 11.065 |
| B 6M | -8.416 | 0.090 | 0.289 | 6.995 | -1.043 |

The matched change from H +2M to H +10M was -1.98 cm. The root-height contribution was -2.27 cm and the three angular costs together contributed +0.30 cm.

## Measurement checks

- Use only passing eight-second trials. The first second is excluded. Each loaded foot contributes one observation per 125 Hz sample with force at least 5% of body weight. Both feet can count at a given time. These observations are correlated within each trial.
- Each usable full stance contributes the lowest two-consecutive-sample maximum with both samples loaded. A stance is lowered at 2 cm or less. The higher of those two samples provides the joint coordinates. Averages in this report therefore differ from the primary report’s medians over all loaded samples.
- Distances measured from 400 recorded MuJoCo leg poses match the 20 cm torso offset, 45 cm thigh, 50 cm shin and 20 cm foot, with a maximum rounding discrepancy of 0.011 mm. The 6 cm capsule radius follows the archived detector. The reconstructed lower foot edge and stance minima match the stored scoring implementation.
- A foot-level load does not measure pressure directly beneath its heel. Archived evaluation poses cannot establish how frequently a reward was earned during training.
- Matched starts were 510000, 510001, 510002, 510004, 510005, 510007, 510008, 510010, 510013, 510018, 510019.
- [Stance records](Joint-Stances.csv) include zero-based sample indices, joint angles in degrees and height terms in centimetres. The underlying inputs are the archived diagnostic records of 4E.10 and 4E.7.
