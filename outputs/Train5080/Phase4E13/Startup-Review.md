# Why the first flight repair failed

**All 20 R1 trials ended before the walker established a sustained gait.** Median duration was 1.680 s, with a range of 1.656–1.720 s. Every trial crossed below 0.80 m in torso height on its final step. Median vertical speed then was -1.20 m/s and median absolute tilt was only 4.2°. The body sank while the torso remained close to upright.

## How the motion broke down

Across all 20 R1 trials, the largest front-to-back foot separation through 0.8 s was approximately 1.09 cm. By 1.6 s, one knee had folded sharply while the other foot trailed far behind the hip. The higher foot bore zero load across all 100 force samples from 1.4 to 1.6 s. Its knee command held at −1 for all 25 control ticks. The higher foot was the left in 12 trials and the right in 8.

These medians use the same 19 initial states where R0 passed the flight-specific walking screen. They describe startup only. The formal repair comparison had zero eligible pairs.

| Startup measurement | R0 | R1 |
|---|---:|---:|
| Maximum front-to-back foot separation by 0.8 s (cm) | 23.29 | 0.51 |
| Time with both feet loaded in the first 0.8 s (%) | 54.25 | 80.50 |
| Mean absolute left–right action difference in the first 0.8 s | 0.355 | 0.065 |
| Higher foot’s knee command at −1 from 1.4 to 1.6 s (%) | 4 | 100 |
| Higher foot’s knee flexion at 1.6 s (°) | 6.2 | 151.1 |
| Higher foot’s clearance at 1.6 s (cm) | 17.9 | 76.9 |
| Other foot’s position relative to hip at 1.6 s (cm, forward positive) | 2.1 | -78.5 |
| Torso height at 1.6 s (m) | 1.356 | 0.868 |
| Torso vertical velocity at 1.6 s (m/s, up positive) | 0.155 | -0.671 |

The higher foot is selected at 1.6 s separately in each trial. Positions use the foot capsule center along the travel axis and its lowest edge for clearance. Both feet count as loaded when each bears at least 5% of body weight at that sample. The action difference averages absolute differences between corresponding hip, knee and ankle commands. This descriptive analysis uses raw 500 Hz loads and 125 Hz controls. Time windows exclude the right endpoint for samples and include it for poses.

## What the training logs establish

The original R1 trained from scratch for 2 million environment steps with the same initialization as R0, training seed 37401. It did not start from R0’s trained policy. The R1 log records 313 PPO iterations and 78,130 optimizer steps with no shortened updates. Of 15,224 completed training episodes, all ended in falls. The final 100 averaged 208.7 control steps (1.670 s), compared with 1,000 steps (8.000 s) for R0. These training counts are separate from the 20 deterministic evaluation starts.

R1 retained the stride rewards and added a cost of 0.50 per control tick when neither foot individually carried at least 5% of body weight on the first physics substep. One foot alone can avoid that cost without a left–right transfer. That may help explain the failure to alternate support. A single training seed and budget cannot establish whether this term caused the collapse or whether longer training would resolve it.

## Original decision rule

R0 completed 19/20 trials and 19/20 passed the flight-specific walking screen with a 20% ceiling. All 19 walking trials exceeded the strict 10% limit. Their mean unsupported fraction was 11.68%. The detector requires a complete 8 s trial, scores the last 7 s and discards contact bursts shorter than 8 ms. **R1 has no valid flight score.** The 0/20 walking count cannot be interpreted as a 0% fault rate.

The original protocol requires at least 16 walks per arm, at least 16 strict R1 walks and at least 10 pairs whose walking speeds differ by at most 0.20 m/s. Across those pairs the fault must occur in at least 30% of R0 trials and at most 10% of R1 trials.

## Reproduction

Run `python3 -B work/train5080/p4e13/why/startup.py` from the project root with NumPy installed. The script checks the 4E.6 model, normalizer and telemetry hashes, verifies paired initial states 462000–462019 and replays the offline scoring rules. [Per-trial measurements](Startup-Review.csv) include all starts. Missing measurements indicate an unavailable time point or an unscored trial.
