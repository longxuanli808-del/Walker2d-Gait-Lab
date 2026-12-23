"""4E.22 Rapid. Matched R0 and V3 continuations from the verified 8M source."""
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
from evaluation import STAGES, STARTS, STEPS, capture
RUN = "p4e22"
SEEDS = (910101, 911101, 912101)
BLOCK = 2_000_000
OFFSET = 8_000_000
LR = 0.000075
SOURCE_WEIGHTS = "bc04b1b7ec01b2409505b209297e00e2d5fc052c67a72117c9ca9cfdf5067541"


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


def verify_source():
    meta = read(HERE/"source.json")
    assert meta["origin"] == "p4e07/cadence0-47401"
    assert sha(HERE/"gait_reward.py") == meta["reward"]
    assert sha(HERE/"bilateral.py") == meta["bilateral"]
    folder = safe(ROOT/"checkpoints"/meta["origin"])
    hashes = signature(folder, OFFSET)
    if hashes != meta["checkpoint"]:
        raise ValueError("Unrecognized 4E.7 source model or normalizer")
    return folder / f"step-{OFFSET}", hashes


def adam(model):
    counts = {int(x["step"].item()) for x in model.policy.optimizer.state.values()}
    assert len(counts) == 1
    return counts.pop()


def check_counters(model, cumulative):
    assert cumulative % BLOCK == 0 and model.num_timesteps == cumulative
    assert model._n_updates == 3130*(cumulative//BLOCK)
    assert adam(model) == 78130*(cumulative//BLOCK)


def weights(net):
    return hashlib.sha256(b"".join(x.detach().cpu().numpy().tobytes()
                                   for x in net.policy.parameters())).hexdigest()


def eval_source(check_only=False):
    import gymnasium as gym
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
    from bilateral import PooledStats, TwinPolicy
    from sample import TASK, preview, publish
    src, origin = verify_source()
    net = PPO.load(str(src.with_suffix(".zip")), device="cpu")
    assert isinstance(net.policy, TwinPolicy) and net.seed == 47401
    check_counters(net, OFFSET)
    assert weights(net) == SOURCE_WEIGHTS
    norm = VecNormalize.load(str(src.with_suffix(".pkl")), DummyVecEnv([lambda:gym.make(TASK)]))
    try:
        assert isinstance(norm.obs_rms, PooledStats) and norm.norm_obs and norm.norm_reward
        norm.training = False
        norm.norm_reward = False
        if check_only:
            return weights(net)
        out = safe(ROOT/"results"/RUN/"source"/"Rapid")
        out.mkdir(parents=True, exist_ok=False)
        publish(out/"config.json",dict(run=RUN, split="validation", seed=47401, steps=OFFSET, initial=weights(net), checkpoint=origin, start=now(),
                                       source="p4e07/cadence0-47401", eval_starts=list(STARTS)))
        publish(out/"previews.json",[dict(steps=OFFSET, **preview(net, norm, OFFSET, out, "cadence"))])
        score = capture(net, norm, "source", 47401, origin, out)
        print("Rapid source", score["walking"], "walks", score["symptom_n"], "events", flush=True)
    finally:
        norm.close()


def check():
    import numpy as np
    import sensors, detector, heel, measures, placement
    from sample import TASK
    from vec import make_vec, reset_base
    for module in (sensors, detector, heel, measures, placement):
        module.selftest()
    initial = eval_source(check_only=True)
    assert tuple(reset_base(s) for s in SEEDS) == SEEDS
    reset_seeds = {s+i for s in SEEDS for i in range(128)}
    assert len(reset_seeds) == 3*128 and reset_seeds.isdisjoint(STARTS)
    obs = []
    for reward in STAGES.values():
        vec = make_vec(TASK, 16, reward)
        try:
            for seed in SEEDS:
                assert vec.seed(seed) == list(range(seed, seed + 16))
            current = vec.reset()
            assert current.shape == (16,17)
            pos, r, _, _ = vec.step(np.zeros((16,6), dtype="f"))
            assert np.isfinite(r).all() and np.isfinite(pos).all()
            obs.append((current, pos))
        finally:
            vec.close()
    assert all(np.array_equal(x,y) for x,y in zip(*obs))
    print("Rapid source hashes, loaded PPO and Adam counters, evaluation and vector checks passed.", initial, flush=True)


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
    from sample import TASK, publish, preview
    from vec import make_vec, reset_base

    total = STEPS
    src, origin = verify_source()
    previews = []
    spec = dict(run=RUN, group=stage, seed=seed, task=TASK, start=now(), source="p4e07/cadence0-47401",
                eval_starts=list(STARTS), split="validation", ground_gate=False,
                checkpoint=origin, cpu=True, workers=4, envs=128, steps=total, rollout=50, last_of_each_2M=25,
                epochs=10, batch_size=256, lr=LR, target_kl=None, policy="TwinPolicy", feature_stats="pooled",
                mlp=[64, 64], gamma=.99, gae_lambda=.95, device="cpu", norm_obs=True, norm_rew=True,
                restart_at=[], initial_offset=OFFSET,
                env_seed_start=reset_base(seed), reset_base=reset_base(seed), reward_arm=STAGES[stage],
                reward_files={k:sha(HERE/k) for k in (['gait_reward.py'] if stage=='R0' else ['gait_reward.py','v3.py','placement.py'])},
                files={f.name:sha(f) for f in HERE.iterdir() if f.suffix in (".py", ".json")},
                lock=sha(safe(ROOT / "requirements-lock.txt")),
                versions={m.__name__:m.__version__ for m in (torch, mujoco, np, gym, sb3)})
    state["reset_base"] = reset_base(seed)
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

    def snapshot(net, s):
        check_counters(net, OFFSET+s)
        path = ck / f"step-{s}"
        net.save(str(path) + ".zip")
        vec.save(str(path) + ".pkl")
        state["checkpoints"].append(signature(ck, s))
        publish(out / "checkpoints.json", state["checkpoints"])
        signal = preview(net, vec, s, out, "cadence", seed=407000)
        signal.update({k:state.get(k) for k in ("steps", "length", "iterations", "reward", "entropy",
                                             "std", "kl", "loss", "policy_loss", "value_loss", "clip_fraction")})
        previews.append(signal)
        publish(out/"previews.json", previews)

    def update(model, s):
        nonlocal last
        memory = psutil.virtual_memory()
        if memory.available < 1400 * 2**20:
            raise MemoryError("Available memory below 1.4 GiB")
        elapsed = time.monotonic() - started
        rss = sum(p.memory_info().rss for p in [pid, *pid.children(recursive=True)] if p.is_running())
        steps = s - state["steps"]
        assert steps in (3200, 6400)
        adam_steps = adam(model) - 78130*((OFFSET)//BLOCK)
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
                   epochs_entered=model._n_updates-3130*((OFFSET)//BLOCK))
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
            s = self.num_timesteps - OFFSET
            if s == 6400:
                rb = self.rollout_buffer
                keys = ("observations", "actions", "episode_starts", "values")
                state["common_rollout"] = hashlib.sha256(b"".join(getattr(rb,k).tobytes() for k in keys)).hexdigest()
                state["first_rollout"] = hashlib.sha256(b"".join(getattr(rb,k).tobytes() for k in
                    ("observations","actions","rewards","episode_starts","values","returns","advantages"))).hexdigest()
            super().train()
            update(self, s)

    # Both arms start from the same policy, optimizer, observation and reward statistics.
    # New episodes and sampling streams are paired within each continuation seed.
    physics = make_vec(TASK, 128, STAGES[stage])
    vec = None
    try:
        vec = VecNormalize.load(str(src.with_suffix(".pkl")), physics)
        assert isinstance(vec.obs_rms, PooledStats) and vec.norm_obs and vec.norm_reward
        vec.training = True
        net = Walker.load(str(src.with_suffix(".zip")), env=vec, device="cpu",
                          force_reset=True, learning_rate=LR, seed=seed)
        assert isinstance(net.policy, TwinPolicy)
        check_counters(net, OFFSET)
        assert net.n_steps == 50 and net.batch_size == 256 and net.n_epochs == 10 and net.lr_schedule(1.) == LR
        assert net.target_kl is None and net.seed == seed
        net.set_random_seed(seed)
        assert list(physics._seeds) == list(range(reset_base(seed),reset_base(seed)+128))
        state["initial"] = weights(net)
        state["source"] = origin
        assert state["initial"] == SOURCE_WEIGHTS
        record(status="running")
        net.learn(total_timesteps=total, reset_num_timesteps=False, callback=Watch())
        check_counters(net, OFFSET+total)
        assert state["steps"] == total and state["iterations"] == 313*(total//BLOCK)
        assert all(torch.isfinite(x).all() for x in net.policy.parameters())
    finally:
        (vec if vec is not None else physics).close()
    record(status="evaluating")
    ref = state["checkpoints"][-1]
    assert signature(ck,total) == ref
    base = ck / f"step-{total}"
    loaded = sb3.PPO.load(str(base.with_suffix(".zip")), device="cpu")
    check_counters(loaded, OFFSET+total)
    assert weights(loaded) == weights(net)
    norm = VecNormalize.load(str(base.with_suffix(".pkl")), DummyVecEnv([lambda:gym.make(TASK)]))
    try:
        assert isinstance(norm.obs_rms, PooledStats) and norm.norm_obs
        norm.training = False
        norm.norm_reward = False
        scores = capture(loaded, norm, stage, seed, ref, out)
    finally:
        norm.close()
    publish(out / "summary.json", dict(seed=seed, stage=stage, steps=total, cumulative_steps=OFFSET+total,
            initial=state["initial"], common_rollout=state["common_rollout"], first_rollout=state["first_rollout"],
            iterations=state["iterations"], trace_sha256=scores["trace_sha256"],
            adam_steps=state["adam_steps"], updates=state["iterations"]*10,
            elapsed=time.monotonic()-started, completed=now(), reloaded=True))
    record(status="done", walking=scores["walking"], strict_walks=scores["strict_walks"],
           symptom_n=scores["symptom_n"], unloaded=scores["unloaded"])


def main(stage, seed):
    from sample import publish
    assert stage in STAGES and seed in SEEDS
    ck = safe(ROOT/"checkpoints"/RUN/str(seed)/stage)
    out = safe(ROOT/"results"/RUN/str(seed)/stage)
    for folder in (ck, out):
        folder.mkdir(parents=True, exist_ok=True)
        if any(folder.iterdir()):
            raise FileExistsError(f"Stage folder already contains data: {folder}")
    with (out/'started.txt').open('x') as f:
        print(now(),os.getpid(),file=f)
    state = dict(run=RUN, seed=seed, stage=stage, group=stage, pid=os.getpid(), status="waiting", steps=0,
                 total=STEPS, iterations=0, adam_steps=0, checkpoints=[], episodes=0, falls=0, fps=0)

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
    assert ROOT == Path(".") and Path(sys.prefix).resolve() == ROOT/".venv"
    assert HERE.parent.name == RUN and os.environ["USERNAME"].lower() == "local_runner"
    os.chdir(ROOT)
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    if sys.argv[1:] == ["--check"]:
        check()
    elif sys.argv[1:] == ["--source"]:
        eval_source()
    elif len(sys.argv)==3:
        main(sys.argv[1], int(sys.argv[2]))
    else:
        raise ValueError("Expected --check, --source or R0/R3 SEED")
