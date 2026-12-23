# Walking audit before Phase 4D

## Decision

Treat earlier policies as references or failure examples. The next comparison needs a baseline and a repair that both walk. A fall, a stationary trial or a persistent leading foot cannot count as removal of the target fault.

| Archive | Policy checkpoints | Trials | Completed 8 s | Passed original screen | Passed revised walking checks¹ |
|---|---:|---:|---:|---:|---:|
| p3gait01 | 12 | 200 | 178 | 79 | 0 |
| p4walk01 | 18 | 360 | 358 | 200 | 0 |
| p4b01 | 6 | 120 | 120 | 80 | 0 |
| p4c02 | 2 | 40 | 40 | 0 | 0 |

¹ All 720 archived trial records use a common 10% unsupported-time limit in this column. The separate flight experiment allows up to 20% in both arms. The archive includes completed scored checkpoints only. Training previews, unfinished pairs and the interrupted 4C launch are excluded. Each trial is a reset of a policy. Counts across checkpoints include shared starts and repeated fits.

## What limited acceptance

Each record is one evaluation of a saved policy from a specified starting state. Of 720 trials from 38 checkpoints, 696 lasted the full eight seconds. Applying only the same Phase 3 criteria to all archives gives 379 passes. Using the criteria in effect at the time gives 359. The difference comes from 20 Phase 4C trials that failed its added checks.

The following breakdown assigns each previously accepted trial to its first failure in the order shown. Errors can overlap. The order only explains the counts.

| Check | Entered | Failed here | Remaining |
|---|---:|---:|---:|
| Both feet take sustained turns in front | 359 | 196 | 163 |
| Enough measured strikes, forward landings and adequate median separation | 163 | 143 | 20 |
| Relative difference between median right and left placements at most 25% | 20 | 20 | 0 |

The last group consists entirely of Phase 3 B101 at 10M. Placement is the horizontal distance from the trailing foot center to the landing foot center at touchdown. The relative gap is the absolute difference of the two side medians divided by their mean. These trials also triggered the near-floor motion flag. The 25% cutoff is an exploratory choice. Independent confirmation of its suitability for this task is pending.

Of 359 previously accepted trials, 359 missed the revised placement test. Of 22 trials that met this test across the archive, 22 missed speed, posture and ground support simultaneously. A zero joint pass count does not establish that every policy was unable to walk.

Changing one threshold at a time gave at most 0 joint passes. The sensitivity ranges were 80–160 ms for low-clearance motion, 0.20–0.40 for step-interval variability, 20–30% for placement asymmetry and 5–15% for unsupported time. Changes such as a different definition of step placement are outside this check. The archived sample lacks a clear passing example for empirical calibration. Future positive and negative examples need independent review.

## Four examples

- **Phase 3, B101 at 10M.** The original screen accepted 20/20. Both feet exchanged the lead repeatedly in 20/20. Mean trial-median placement measured 45.0 cm right and 29.1 cm left. Relative asymmetry averaged 42.9%. The symmetry test passed 0/20. The near-floor motion check passed 0/20. A foot skimming above the floor need not touch it.
- **Phase 4, pair 9 repair.** The right foot stayed ahead throughout the measured interval in 20/20 starts. The revised test accepted 0/20.
- **Phase 4B, pair 3 repair.** Original passes were 20/20. Sustained changes in lead passed 0/20. A change of load can occur without one foot stepping past the other.
- **Phase 4C, first pilot repair.** Mean post-warm-up speed was 0.005 m/s. Walking passed 0/20. A low count of fast steps at this speed cannot demonstrate a fix.

## Candidate sensor replays for calibration only

The [25 fps preview ranking](Calibration-Previews.csv) covers the 22 other B101 and B302 checkpoints with saved model and normalization hashes. It excludes the 2M and 10M records already audited. The three closest references were B101 at 7,004,800, 6,000,000 and 8,000,000 steps. Estimated placement asymmetry at these checkpoints was 35–37%, already outside the 25% screen. No clear positive control emerged.

One display start per policy (84000) gives geometric contact flags every 40 ms. The ranking script interpolates contact location at floor crossing and uses observed swing peaks. It filters resets, sparse or low steps, major lead bias, speed and posture. It prioritizes regular alternating steps over at least 5 s, then lower asymmetry. The recording cannot resolve brief contacts, 20 ms load peaks or slip. These exploratory rankings guide fresh sensor trials and remain outside the study counts.

## How the screen works

Scores use 7 s after a 1 s warm-up. The 125 Hz poses and 500 Hz load samples define each trial independently of the reward. Velocity must be 1.0–1.6 m/s. Mean foot loading must reach half of body weight. Mean absolute trunk tilt must stay at or below 10°. Each foot must deliver at least 30% of total impulse. Support must change at least once per second on average. Sustained loaded slip must occupy at most 10% of the interval.

Both feet must lead for at least 25% of poses each, with at least seven changes of lead held for 40 ms at 10 cm separation. Each foot needs at least three measured strikes following a swing. At least 75% must land 10 cm ahead. Median placement must reach 15 cm per side, and the absolute difference must be at most 25% of the two medians’ mean. Each foot must clear 2 cm at the median swing peak, and at least 75% of swings must clear 1 cm.

The added near-floor test flags 120 ms or more of continuous motion below 1 cm. Each 8 ms interval must show either unloaded horizontal motion faster than 0.20 m/s or contact slip above 0.20 m/s with at least 5% body-weight loading in at least three physics samples. This is a proxy for skimming or sliding. It does not prove frictional drag.

Contact filtering discards bursts shorter than 8 ms above the 5% loading threshold, bridges interruptions shorter than 40 ms and requires 20 ms support. A verified step follows a complete swing with at least 1 cm lift and lands at least 10 cm in front. A repeated strike of the previous leading side earns no step. Require three alternating steps per foot, at least 5 s from first to last and an interval coefficient of variation at most 0.30.

## Separate target variables

- Rapid short steps require more than 5 verified steps per second **and** median placement under 30 cm. Frequency is the inverse mean alternating step interval. A support switch alone does not count.
- At each verified touchdown, take the largest 20 ms mean of that foot’s load within the first 80 ms of stance, stopping at toe-off. Sort these peaks across both feet and take the lower 90th percentile at zero-based index floor(0.9 × (N − 1)). A result above four body weights requires at least two high strikes. The old combined peak across all stance times is included for comparison only.
- Excess flight means more than 10% unsupported time. Only the flight comparison admits 10–20% as potentially walkable, to allow this specific fault. Above 20% fails both arms.

The new labels replace upper limits on support switches and combined load in the old 4C definition. Treat them as task outcomes, independent of the shared walking checks. A target can be scored only on eligible walking trials. If none qualify, the numerator has no valid denominator.

## Reproduction and scope

Run the adjacent study scripts from work/train5080/p4d with Python and NumPy. Execute test_measures.py before recheck.py. The audit validates raw archive SHA-256 values and reproduces the Phase 3 detector decisions before applying the new tests. Original files remain unchanged. The rules are exploratory engineering choices informed by earlier trials. The synthetic tests establish specific software behavior. Independent fresh runs and blinded movement review are needed to validate the thresholds.

- [Checkpoint counts](Checkpoints.csv) include trial means and their nonmissing denominators. Measurements include failed gait when a value can still be calculated.
- [Trial records](Episodes.csv) list one row per diagnostic start. Blank fields indicate unavailable measurements. Raw target flags are descriptive outside walking trials.
- [Sensitivity](Sensitivity.csv) varies one cutoff at a time under the reference definition. The primary column identifies the chosen value.
- [Inputs](Inputs.csv) lists hashes for the original trial arrays and the detector source.
