"""Phase 4E.16. Independent CPU PPO continuations, with stage-relative progress."""
from collections import deque
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[k] = "1"

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
RUN = "p4e16"
SEEDS = (610001, 610002, 610003)
BLOCK = 2_000_000
LR = 0.000075
PARENT = {"H": "C", "V3": "H", "U": "V3", "V4": "V3"}
BUDGET = {"C": 8_000_000, "H": 10_000_000, "V3": 8_000_000, "U": 8_000_000, "V4": 8_000_000}
# SB3's saved step counter is relative to C after the first H adaptation.
START = {"H": 0, "V3": 10_000_000, "U": 18_000_000, "V4": 18_000_000}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe(path):
    assert path.is_relative_to(ROOT) and ".." not in path.parts
    if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError(f"Unexpected link in {path}")
    return path


def read(path):
    return json.loads(safe(path).read_bytes())


def signature(folder, step):
    base = folder / f"step-{step}"
    return dict(steps=step, model=sha(safe(base.with_suffix(".zip"))), norm=sha(safe(base.with_suffix(".pkl"))))


def verify_source(results, stage, seed):
    source = PARENT[stage]
    step = BUDGET[source]
    folder = safe(ROOT / "checkpoints" / RUN / str(seed) / source)
    hashes = signature(folder, step)
    ref = read(results / source / "checkpoints.json")[-1]
    assert all(hashes[k] == ref[k] for k in hashes)
    return folder / f"step-{step}", hashes


def check():
    """Exercise the Windows dependencies, all reward variants, reset blocks and vector IPC."""
    import gymnasium as gym
    import numpy as np
    import psutil
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import VecNormalize
    import bilateral, detector, evaluate, gait_reward, protocol, sensors
    from sample import TASK
    from vec import make_vec
    detector.selftest()
    protocol.selftest()
    sensors.selftest()
    gait_reward.v3_reward.selftest()
    gait_reward.v4_reward.selftest()
    obs = []
    for stage in PARENT:
        with gait_reward.Walk(gym.make(TASK), stage) as env:
            o, _ = env.reset(seed=610001)
            if stage == "U":
                assert env.ticks == 62500
            o, r, _, _, _ = env.step(np.zeros(6, dtype="f"))
            assert np.isfinite(r)
            obs.append(o)
    assert all(np.array_equal(o, obs[0]) for o in obs)
    vec = make_vec(TASK, 16, "U")
    try:
        for i, seed in enumerate(SEEDS):
            first = 610001 + 1000 * i
            assert vec.seed(seed) == list(range(first, first + 16))
            assert vec.reset().shape == (16, 17)
            pos, reward, _, infos = vec.step(np.zeros((16, 6), dtype="f"))
            assert pos.shape == (16, 17) and np.isfinite(reward).all()
            assert all(i["foot_trace"][0] > 62500 for i in infos)
    finally:
        vec.close()
    print("Toe validation dependencies, detector, reward and worker checks passed.", flush=True)


def fit(stage, seed, out, ck, state, record):
    import gymnasium as gym
    import mujoco
    import numpy as np
    import psutil
    import torch
    import stable_baselines3 as sb3
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
    from bilateral import PooledStats, TwinPolicy
    from evaluate import panel
    from sample import TASK, publish
    from vec import make_vec

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    total = BUDGET[stage]
    offset = START[stage]
    src, origin = verify_source(out.parent, stage, seed)
    spec = dict(run=RUN, group=stage, seed=seed, task=TASK, start=now(), source=PARENT[stage],
                checkpoint=origin, cpu=True, workers=4, envs=128, steps=total, rollout=50, last_of_each_2M=25,
                epochs=10, batch_size=256, lr=LR, target_kl=None, policy="TwinPolicy", feature_stats="pooled",
                mlp=[64, 64], gamma=.99, gae_lambda=.95, device="cpu", norm_obs=True, norm_rew=True,
                restart_at=[BLOCK] if stage=="H" else [], initial_offset=offset,
                env_seed_start=610001 + 1000*(seed-610001), reward_arm=stage,
                files={f.name:sha(f) for f in HERE.iterdir() if f.suffix in (".py", ".json")},
                lock=sha(safe(ROOT / "requirements-lock.txt")),
                versions={m.__name__:m.__version__ for m in (torch, mujoco, np, gym, sb3)})
    publish(out / "config.json", spec)
    started = time.monotonic()
    pid = psutil.Process()
    last = 0.
    rewards = []
    episode_lengths = deque(maxlen=100)

    class Watch(BaseCallback):
        def __init__(self):
            super().__init__()
            self.lens = np.zeros(128, np.int32)

        def _on_step(self):
            rewards.append(float(vec.get_original_reward().mean()))
            self.lens += 1
            for i in np.flatnonzero(self.locals["dones"]):
                state["episodes"] += 1
                state["falls"] += int(not self.locals["infos"][i]["TimeLimit.truncated"])
                episode_lengths.append(int(self.lens[i]))
                self.lens[i] = 0
            return True

    def adam(model):
        counts = {int(x["step"].item()) for x in model.policy.optimizer.state.values()}
        assert len(counts) == 1
        return counts.pop()

    def check_counters(model, cumulative):
        assert cumulative % BLOCK == 0
        assert model._n_updates == 3130*(cumulative//BLOCK)
        assert adam(model) == 78130*(cumulative//BLOCK)

    def snapshot(net, s):
        check_counters(net, BUDGET["C"]+offset+s)
        path = ck / f"step-{s}"
        net.save(str(path) + ".zip")
        vec.save(str(path) + ".pkl")
        state["checkpoints"].append(signature(ck, s))
        publish(out / "checkpoints.json", state["checkpoints"])

    def update(model, s):
        nonlocal last
        memory = psutil.virtual_memory()
        if memory.available < 1400 * 2**20:
            raise MemoryError("Available memory below 1.4 GiB")
        elapsed = time.monotonic() - started
        rss = sum(p.memory_info().rss for p in [pid, *pid.children(recursive=True)] if p.is_running())
        steps = s - state["steps"]
        assert steps in (3200, 6400)
        adam_steps = adam(model) - 78130*((BUDGET["C"] + offset)//BLOCK)
        expected = 10*((steps+255)//256)
        assert adam_steps - state["adam_steps"] == expected

        def metric(k):
            m = model.logger.name_to_value.get("train/"+k)
            return float(m) if m is not None and np.isfinite(m) else None

        ent = metric("entropy_loss")
        row = dict(steps=s, elapsed=round(elapsed, 2), fps=round(s/max(.001,elapsed),1),
                   availableGiB=round(memory.available/2**30,2), systemGiB=round(memory.total/2**30,2),
                   rssGiB=round(rss/2**30,3), cpu=psutil.cpu_percent(), ram=memory.percent,
                   episodes=state["episodes"], falls=state["falls"],
                   length=round(float(np.mean(episode_lengths)),3) if episode_lengths else None,
                   iterations=state["iterations"]+1, reward=float(np.mean(rewards)), 
                   entropy=-ent if ent is not None else None, kl=metric("approx_kl"), std=metric("std"),
                   loss=metric("loss"), value_loss=metric("value_loss"), policy_loss=metric("policy_gradient_loss"),
                   clip_fraction=metric("clip_fraction"), adam_steps=adam_steps, used_minibatches=expected,
                   epochs_entered=model._n_updates-3130*((BUDGET["C"]+offset)//BLOCK))
        rewards.clear()
        state.update(row)
        with (out/"metrics.jsonl").open("a", encoding="utf8") as f:
            print(json.dumps(row,allow_nan=False), file=f)
        if s % BLOCK == 0:
            snapshot(model, s)
        if s % BLOCK == 0 or time.monotonic() - last > 2:
            record()
            print(f'{now()} {stage} {seed} {s:,}/{total:,}   {state["fps"]:,.0f} steps/s   RAM {state["availableGiB"]} GiB free',flush=True)
            last = time.monotonic()

    class Walker(sb3.PPO):
        def collect_rollouts(self, env, callback, rollout_buffer, n_rollout_steps):
            boundary = (self.num_timesteps//BLOCK + 1)*BLOCK
            n = min((boundary-self.num_timesteps)//128, n_rollout_steps)
            assert n in (25, 50)
            rollout_buffer.buffer_size = n
            return super().collect_rollouts(env, callback, rollout_buffer, n)

        def train(self):
            s = self.num_timesteps - offset
            if s == 6400:
                rb = self.rollout_buffer
                keys = ("observations", "actions", "episode_starts", "values")
                state["common_rollout"] = hashlib.sha256(b"".join(getattr(rb,k).tobytes() for k in keys)).hexdigest()
                state["first_rollout"] = hashlib.sha256(b"".join(getattr(rb,k).tobytes() for k in
                    ("observations","actions","rewards","episode_starts","values","returns","advantages"))).hexdigest()
            super().train()
            update(self, s)

    # Replicate 4E.9 -> 4E.10 by restarting episodes, the sampler and the worker
    # processes after exactly 2M H transitions, restoring both normalizers and Adam.
    for begin, end in ([(0, BLOCK), (BLOCK, total)] if stage == "H" else [(0, total)]):
        first_h = stage == "H" and begin == 0
        if begin:
            assert signature(ck, begin) == state["checkpoints"][-1]
            src = ck / f"step-{begin}"
            episode_lengths.clear()
        vec = VecNormalize.load(str(src.with_suffix(".pkl")), make_vec(TASK, 128, stage))
        try:
            assert isinstance(vec.obs_rms, PooledStats)
            vec.training = True
            vec.norm_reward = True
            net = Walker.load(str(src.with_suffix(".zip")), env=vec, device="cpu",
                              force_reset=True, learning_rate=LR, seed=seed)
            assert isinstance(net.policy, TwinPolicy)
            assert net.num_timesteps == (BUDGET["C"] if first_h else offset + begin)
            check_counters(net, BUDGET["C"]+offset+begin)
            assert net.n_steps==50 and net.batch_size==256 and net.n_epochs==10 and net.lr_schedule(1.)==LR
            assert net.target_kl is None and net.seed==seed
            net.set_random_seed(seed)
            if not begin:
                state["initial"] = hashlib.sha256(b"".join(x.detach().numpy().tobytes() for x in net.policy.parameters())).hexdigest()
            record(status="running")
            net.learn(total_timesteps=end-begin, reset_num_timesteps=first_h, callback=Watch())
            assert net.num_timesteps == offset + end
            assert state["iterations"] == 313 * (end//BLOCK)
            assert all(torch.isfinite(x).all() for x in net.policy.parameters())
        finally:
            vec.close()
    record(status="evaluating")
    ref = state["checkpoints"][-1]
    assert signature(ck,total) == ref
    base = ck / f"step-{total}"
    loaded = sb3.PPO.load(str(base.with_suffix(".zip")), device="cpu")
    assert loaded.num_timesteps == offset+total
    check_counters(loaded, BUDGET["C"]+offset+total)
    assert all(torch.equal(a, b) for a,b in zip(loaded.policy.parameters(),net.policy.parameters()))
    norm = VecNormalize.load(str(base.with_suffix(".pkl")), DummyVecEnv([lambda:gym.make(TASK)]))
    try:
        norm.training = False
        norm.norm_reward = False
        scores = panel(loaded, norm, out, seed, stage, ref)
        if stage == "V3":
            scores["dev"] = panel(loaded, norm, out, seed, stage, ref, dev=True)
        scores.update(stage=stage, seed=seed)
        publish(out / "score.json", scores)
    finally:
        norm.close()
    publish(out / "summary.json", dict(seed=seed, stage=stage, steps=total, cumulative_steps=BUDGET["C"]+offset+total,
            initial=state["initial"], common_rollout=state["common_rollout"], first_rollout=state["first_rollout"],
            adam_steps=state["adam_steps"], updates=state["iterations"]*10,
            elapsed=time.monotonic()-started, completed=now(), reloaded=True))
    record(status="done", walking=scores["walking"], symptom_n=scores["symptom_n"])


def main(stage, seed):
    from sample import publish
    assert stage in PARENT and seed in SEEDS
    assert ROOT == Path(".") and Path(sys.prefix).resolve() == ROOT/".venv"
    assert os.environ["USERNAME"].lower() == "local_runner"
    os.chdir(ROOT)
    ck = safe(ROOT/"checkpoints"/RUN/str(seed)/stage)
    out = safe(ROOT/"results"/RUN/str(seed)/stage)
    for folder in (ck, out):
        folder.mkdir(parents=True, exist_ok=True)
        if any(folder.iterdir()):
            raise FileExistsError(f"Stage folder already contains data: {folder}")
    state = dict(run=RUN, seed=seed, stage=stage, group=stage, pid=os.getpid(), status="waiting", steps=0,
                 total=BUDGET[stage], iterations=0, adam_steps=0, checkpoints=[], episodes=0, falls=0, fps=0)

    def record(**msg):
        state.update(msg, updated=now())
        publish(out/"state.json", state)

    record()
    try:
        fit(stage, seed, out, ck, state, record)
    except BaseException as exc:
        traceback.print_exc()
        record(status="failed", error=repr(exc)[:512])
        raise


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
    else:
        main(sys.argv[1], int(sys.argv[2]))
