# Walker2d-v5 reward comparison

Train one CPU PPO policy per command. Arm A uses the environment's native reward.
Arm B replaces the forward-speed objective with a 1.30 m/s target, posture and
stability costs, and contact incentives. Both use the same dynamics, termination
rules, training seed (42) and stock evaluation environment.

## Run

From the repository root, activate a fresh Python environment (Python 3.12 or
3.13 recommended) and use the following commands. Use a CPU build of PyTorch
if preferred. The scripts do not require a GPU, a display or a remote service.

```sh
python -m pip install -r training/ab/requirements.txt
python training/ab/train.py probe A
python training/ab/train.py probe B
```

A probe performs 16,000 transitions and two final evaluation episodes. It checks
the training and checkpoint pipeline. To train the full pair from scratch, run
these commands sequentially. Each arm uses four spawned workers, 32 environments
per worker, 10 million transitions and 20 final evaluation episodes.

```sh
python training/ab/train.py run A
python training/ab/train.py run B
```

Each command reserves a fresh directory under `training/ab/runs/`, for example
`probe-A/` or `run-B/`. Existing runs, including interrupted ones, are never
resumed or replaced. For a repeat, add a suffix such as `--tag repeat1` to
create `run-B-repeat1/`. This leaves the seed unchanged. Keep Python assertions
enabled. Low available memory can stop a run.

## Read the results

- `summary.json` contains the final metrics after a checkpoint reload.
  Compare `completion` (episode count reaching the time limit), `speed` (mean
  m/s), `flight` (fraction of samples with neither foot touching the floor),
  and `native_return` (mean return under the native reward). Final
  `eval-<steps>.json` files include each start seed and its measurements.
- `checkpoints/step-<steps>.zip` is the model. Keep the matching
  `.pkl` normalization statistics with it. Load only trusted checkpoints.
- `config.json` records the run settings, package versions and source digests.
  See `state.json`, `progress.log` and `metrics.jsonl` for progress.
  The `clip-*.json` files hold sampled kinematics.

This entry point preserves the original PPO schedule, including shortened
rollouts at each two-million-step boundary. The portable requirements allow
platform-specific wheels. The archived environment used Gymnasium 1.4.0,
MuJoCo 3.5.0, Stable-Baselines3 2.9.2, PyTorch 2.14.1, NumPy 2.5.5 and
psutil 7.2.2. Package, CPU and OS differences can change the resulting
trajectories. These are paired single-seed experiments.
