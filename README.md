# Walker2d Gait Lab

What does a simulated walker learn when the reward pays for forward speed? In this experiment, the default policy learned to spend most of its time in the air. A second policy trained to walk at 1.30 m/s kept at least one foot on the ground for 97% of the recorded steps.

[![Two Walker2d policies shown at the 10 million step checkpoint](docs/comparison.png)](https://raw.githubusercontent.com/longxuanli808-del/Walker2d-Gait-Lab/main/outputs/Train5080/AB/AB-Gait-Comparison.mp4)

**[Watch the 64-second comparison](https://raw.githubusercontent.com/longxuanli808-del/Walker2d-Gait-Lab/main/outputs/Train5080/AB/AB-Gait-Comparison.mp4)** · [Explore the training code](training/ab/) · [Read the study](research/Walker2d-Revised.md)

## Compare the gaits

Both policies used PPO in Gymnasium's MuJoCo Walker2d-v5 environment. They shared the training seed (42), simulator dynamics and training budget. Policy A used the native reward. Policy B used a speed target, posture costs and foot-contact incentives. The character in the replay visualizes the simulated trajectory.

At 10 million training steps per policy, both faced the same 20 starting states.

| Policy | Episodes reaching 1,000 steps | Mean speed | Steps with both feet airborne |
| --- | ---: | ---: | ---: |
| A · Native reward | 12/20 | 4.727 m/s | 65.39% |
| B · Walking reward | 20/20 | 1.248 m/s | 2.89% |

Speed is the mean of episode speeds. The airborne fraction pools recorded steps across episodes. The two rewards optimize different goals. With one training seed per policy, these numbers describe this pair of runs.

[Episode measurements](outputs/Train5080/AB/AB-Episodes.csv) · [All checkpoints evaluated](outputs/Train5080/AB/AB-Metrics.csv) · [Reward function](training/ab/gait_reward.py)

## Explore the motion

Download the HTML files and open them locally in a browser. The replays work offline.

- [A/B replay](outputs/Train5080/AB/AB-Replay.html) shows the two policies side by side at different stages of training.
- [Training montage](outputs/Train5080/B2/videos/B2-journey.mp4) follows an earlier run from initialization to two million steps.
- [Toe-support experiment](outputs/Train5080/Phase4E12/Phase4E12-Report.md) includes a [short replay](outputs/Train5080/Phase4E12/Phase4E12-Replay-26M.mp4) of a later gait repair.
- [3D character viewer](outputs/Train5080/B2-Humanoid/B2-3D.html) and [GLB model](outputs/Train5080/B2-Humanoid/B2-Humanoid.glb) show the hoodie character in hand-authored poses. This separate design study uses [Three.js](work/train5080/b2/three/LICENSE). The walking policy controls the planar Walker2d body.

## Check the results

Run these commands from the repository root with Python 3.10 or newer. They use only the standard library.

```sh
python3 work/train5080/b2/ab/metrics.py
cd analysis
python3 verify.py
python3 crosscheck.py
```

The first command regenerates the three A/B CSVs from the archived evaluation and training logs. The other two check a separate [speed-adaptation study](analysis/README.md) against its original score files and evidence ledger.

That study asked whether the history of a gait repair helps a reward editor avoid reintroducing a fault when speed commands change. Across 240 trials, 214 walks were valid and 154 met both the walking and speed criteria. The original faults never recurred in valid walks, even in the comparison condition. These trials therefore cannot tell us whether history prevented recurrence.

## Train a new pair

Start at the repository root. The short runs exercise CPU training, checkpoint reload and evaluation in 16,000 steps per policy.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r training/ab/requirements.txt
python training/ab/train.py probe A
python training/ab/train.py probe B
```

See the [training guide](training/ab/README.md) for full runs, output files and package versions. New runs write to their own directory under `training/ab/runs/`. The figures above come from the original full runs. The short probes test the pipeline.

## Archive guide

| Directory | Contents |
| --- | --- |
| [training/ab](training/ab/) | Portable training entry point, vectorized simulation and measurement code |
| [analysis](analysis/) | Score-level replication, independent checks and source evidence |
| [research](research/) | Research write-up and figures |
| [outputs/Train5080](outputs/Train5080/) | Replays, metrics, phase reports, model checkpoints and normalization statistics |
| [work/train5080](work/train5080/) | Historical experiment scripts, renderers and [3D character source](work/train5080/hoodie3d/) |
| [design](design/) | Character studies |

Historical records are unpacked by phase. The public copy omits machine setup, remote launch tools, local paths, installed environments and redundant working copies. Historical scripts and monitoring pages may expect the original workstation layout. Use the portable training and analysis commands above for local runs. Some source hashes in the original logs refer to files before cleanup. Only load model and pickle files from sources you trust.
