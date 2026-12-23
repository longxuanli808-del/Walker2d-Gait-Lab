"""Paired CPU PPO. One independent process per group, four physics workers of 32."""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections import deque
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path

for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[k] = "1"
here = Path(__file__).resolve().parent


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def log(s):
    line = f"{stamp()} {group} {s}"
    print(line, flush=True)
    with (out / "progress.log").open("a", encoding="utf8") as f:
        print(line, file=f)


def record(**kw):
    st.update(kw, updated=stamp())
    publish(out / "state.json", st)


def run():
    import gymnasium
    import mujoco
    import numpy as np
    import psutil
    import stable_baselines3
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

    from sample import TASK, action, clip, evaluate
    from vec import make_vec

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    saves = set(
        [0, 6400, 16000]
        if probe
        else [
            0,
            102400,
            505600,
            1004800,
            2000000,
            3004800,
            4000000,
            5004800,
            6000000,
            7004800,
            8000000,
            9004800,
            10000000,
        ]
    )
    clips = saves | (
        {12800}
        if probe
        else {b + i * 204800 for b in range(0, total, 2_000_000) for i in range(1, 10)}
    )
    spec = dict(
        run=name,
        group=group,
        task=TASK,
        start=stamp(),
        seed=42,
        clip_seed=73000,
        eval_seed=91000,
        cpu=True,
        workers=4,
        envs=128,
        steps=total,
        rollout=50,
        last_of_each_2M=25,
        epochs=10,
        batch_size=256,
        lr=0.0003,
        mlp=[64, 64],
        gamma=0.99,
        gae_lambda=0.95,
        norm_obs=True,
        norm_rew=True,
        device="cpu",
        save=sorted(saves),
        clips=sorted(clips),
        files={x.name: sha(x) for x in here.glob("*.py")},
        requirements_sha256=sha(here / "requirements.txt"),
        versions={
            m.__name__: m.__version__ for m in [torch, mujoco, np, gymnasium, stable_baselines3]
        },
    )
    publish(out / "config.json", spec)
    vec = VecNormalize(
        make_vec(TASK, 128, group),
        norm_obs=True,
        norm_reward=True,
        clip_obs=10.0,
        clip_reward=10.0,
        gamma=0.99,
    )
    proc = psutil.Process()
    episode_lengths = deque(maxlen=100)
    lens = np.zeros(128, np.int32)
    last = 0.0
    start = None

    class Watch(BaseCallback):
        def _on_step(self):
            lens[:] += 1
            for i in np.flatnonzero(self.locals["dones"]):
                st["episodes"] += 1
                st["falls"] += int(not self.locals["infos"][i]["TimeLimit.truncated"])
                episode_lengths.append(int(lens[i]))
                lens[i] = 0
            return True

    def update(s):
        mem = psutil.virtual_memory()
        if mem.available < 1400 * 2**20:
            raise MemoryError("Available memory below 1.4 GiB")
        elapsed = time.monotonic() - start if start is not None else 0.0
        # Limit accounting to this trainer and its four known physics workers.
        # Sandboxed systems can deny access to another process's memory counters.
        try:
            rss = proc.memory_info().rss + sum(
                psutil.Process(worker.pid).memory_info().rss for worker in vec.venv.workers
            )
        except (psutil.Error, OSError):
            rss = None
        row = dict(
            steps=s,
            elapsed=round(elapsed, 2),
            fps=round(s / max(0.001, elapsed), 1),
            availableGB=round(mem.available / 1e9, 2),
            availableGiB=round(mem.available / 2**30, 2),
            systemGiB=round(mem.total / 2**30, 2),
            rssGiB=round(rss / 2**30, 3) if rss is not None else None,
            cpu=psutil.cpu_percent(),
            ram=mem.percent,
            episodes=st["episodes"],
            falls=st["falls"],
            length=round(float(np.mean(episode_lengths)), 3) if episode_lengths else None,
        )
        st.update(row)
        with (out / "metrics.jsonl").open("a", encoding="utf8") as f:
            print(json.dumps(row), file=f)

    def snapshot(net, s):
        if s in saves:
            path = ck / f"step-{s}"
            net.save(str(path) + ".zip")
            vec.save(str(path) + ".pkl")
            st["checkpoints"].append(
                dict(
                    steps=s, model=sha(path.with_suffix(".zip")), norm=sha(path.with_suffix(".pkl"))
                )
            )
            publish(out / "checkpoints.json", st["checkpoints"])
        if s in clips:
            clip(net, vec, s, out)
            st["clips"].append(s)
            record()
        if s in saves and s != total and (s == 0 or s >= 505600) and not probe:
            st["metrics"] = evaluate(net, vec, s, 20 if s % 2000000 == 0 else 5, out)
            record()

    class CPUWalker(PPO):
        def collect_rollouts(self, env, callback, rollout_buffer, n_rollout_steps):
            boundary = min(total, (self.num_timesteps // 2000000 + 1) * 2000000)
            n = min((boundary - self.num_timesteps) // 128, n_rollout_steps)
            assert n in (25, 50)
            rollout_buffer.buffer_size = n
            return super().collect_rollouts(env, callback, rollout_buffer, n)

        def train(self):
            nonlocal last
            super().train()
            s = self.num_timesteps
            update(s)
            snapshot(self, s)
            now = time.monotonic()
            if s in clips or now - last > 3:
                record()
                log(
                    f"{s:,} / {total:,} | {s / total:.1%} | {st['fps']:,.0f} steps/s | available {st['availableGiB']:.1f} GiB | mean episode length (last 100) {st['length']} steps"
                )
                last = now

    try:
        net = CPUWalker(
            "MlpPolicy",
            vec,
            device="cpu",
            n_steps=50,
            batch_size=256,
            n_epochs=10,
            learning_rate=0.0003,
            gamma=0.99,
            gae_lambda=0.95,
            seed=42,
            verbose=0,
            policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64])),
        )
        st["initial"] = hashlib.sha256(
            b"".join(x.detach().cpu().numpy().tobytes() for x in net.policy.parameters())
        ).hexdigest()
        update(0)
        snapshot(net, 0)
        record(status="running")
        start = time.monotonic()
        net.learn(total_timesteps=total, callback=Watch())
        assert net.num_timesteps == total and st["clips"] == sorted(clips)
        assert all(torch.isfinite(x).all() for x in net.policy.parameters())
        record(status="evaluating")
        base = ck / f"step-{total}"
        loaded = PPO.load(str(base) + ".zip", device="cpu")
        norm = VecNormalize.load(str(base) + ".pkl", DummyVecEnv([lambda: gymnasium.make(TASK)]))
        try:
            norm.training = False
            norm.norm_reward = False
            assert all(
                torch.equal(a, b)
                for a, b in zip(loaded.policy.parameters(), net.policy.parameters())
            )
            x = norm.reset()[0]
            assert np.allclose(action(loaded, norm, x), action(net, vec, x), atol=1e-6)
            metrics = evaluate(loaded, norm, total, 2 if probe else 20, out)
        finally:
            norm.close()
        summary = dict(
            steps=total,
            group=group,
            metrics=metrics,
            initial=st["initial"],
            updates=net._n_updates,
            elapsed=time.monotonic() - start,
            reloaded=True,
            completed=stamp(),
            episodes=st["episodes"],
        )
        publish(out / "summary.json", summary)
        log("Reloaded checkpoint metrics: " + json.dumps(metrics, ensure_ascii=False))
        record(status="done", metrics=metrics, elapsed=summary["elapsed"])
    finally:
        vec.close()


def new_run(mode, group, tag):
    """Reserve the entire output tree in one exclusive mkdir before recording results."""
    parent = here / "runs"
    parent.mkdir(exist_ok=True)
    if parent.is_symlink() or parent.resolve(strict=True) != parent:
        raise SystemExit("Refusing to write through a redirected runs directory.")
    label = f"{mode}-{group}" + (f"-{tag}" if tag else "")
    target = parent / label
    try:
        target.mkdir(exist_ok=False)
    except FileExistsError:
        raise SystemExit(f"Run already exists: {target}. Choose a different --tag.") from None
    return target


def arguments():
    parser = argparse.ArgumentParser(description="Train one Walker2d-v5 PPO arm on CPU.")
    parser.add_argument("mode", choices=("probe", "run"), help="16,000 or 10,000,000 transitions")
    parser.add_argument(
        "group", choices=("A", "B"), help="A: native reward, B: shaped walking reward"
    )
    parser.add_argument("--tag", help="Optional run suffix for repeated experiments")
    args = parser.parse_args()
    if args.tag is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.tag):
        parser.error("--tag must contain 1-48 letters (ASCII), digits, underscores or hyphens")
    if not __debug__:
        parser.error("Run without -O or PYTHONOPTIMIZE so that experiment checks remain enabled.")
    dependencies = ("psutil", "numpy", "torch", "gymnasium", "mujoco", "stable_baselines3")
    missing = [pkg for pkg in dependencies if find_spec(pkg) is None]
    if missing:
        parser.error("Install requirements.txt first. Missing packages: " + ", ".join(missing))
    return args


if __name__ == "__main__":
    args = arguments()
    group = args.group
    probe = args.mode == "probe"
    total = 16_000 if probe else 10_000_000
    out = new_run(args.mode, group, args.tag)
    name = out.name
    ck = out / "checkpoints"
    ck.mkdir()
    # Keep relative simulator logs and plotting caches inside the reserved directory.
    os.chdir(out)
    sys.dont_write_bytecode = True
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["MPLCONFIGDIR"] = str(out / ".matplotlib")
    print(f"Run directory: {out}", flush=True)
    from sample import publish

    st = dict(
        run=name,
        status="waiting",
        group=group,
        steps=0,
        total=total,
        fps=0,
        clips=[],
        checkpoints=[],
        episodes=0,
        falls=0,
    )
    record()
    try:
        run()
    except BaseException as exc:
        record(status="failed", error=str(exc)[:256])
        log("Stopped: " + str(exc)[:200])
        raise
