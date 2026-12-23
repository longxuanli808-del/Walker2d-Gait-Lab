"""Installation checks only. Does not call learn(), update weights or create training data."""
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve():
    raise RuntimeError(r"Use .venv\Scripts\python.exe tools\verify_env.py")
os.environ.setdefault("MPLBACKEND", "Agg")
import torch
import gymnasium as gym
import numpy as np
import mujoco
import imageio_ffmpeg
import pandas as pd
import matplotlib.pyplot as plt
from stable_baselines3 import PPO
from torch.utils.tensorboard import SummaryWriter
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def smoke_env(name):
    env = gym.make(name)
    try:
        obs,_ = env.reset(seed=42)
        policy = PPO("MlpPolicy", env, n_steps=32, batch_size=32, seed=42, device="cpu", verbose=0)
        action,_ = policy.predict(obs,deterministic=True)
        require(env.action_space.contains(action), "invalid action")
        obs,reward,done,truncated,_ = env.step(action)
        require(np.isfinite(obs).all() and np.isfinite(reward), "nonfinite transition")
        require(policy.num_timesteps==0, "unexpected training")
        print(name, obs.shape, action.shape, "reset, predict, step OK")
        return {"obs": list(obs.shape), "action": list(action.shape), "predict_step": True}
    finally:
        env.close()

def main():
    packages = ["torch","mujoco","gymnasium","stable-baselines3","tensorboard","numpy","pandas","matplotlib","imageio","imageio-ffmpeg","psutil"]
    report = {"utc":datetime.now(timezone.utc).isoformat(),"python":platform.python_version(),
              "versions":{n:version(n) for n in packages},"training_steps":0}
    print(report)
    require(torch.cuda.is_available(),"PyTorch cannot use CUDA")
    a = torch.arange(256,device="cuda",dtype=torch.float32).reshape(16,16)
    b = a @ a.T
    torch.cuda.synchronize()
    torch.testing.assert_close(b.cpu(), a.cpu() @ a.cpu().T)
    report["gpu"] = {"name":torch.cuda.get_device_name(), "cuda":torch.version.cuda,
                    "capability":torch.cuda.get_device_capability(), "matrix_check":"passed"}
    print(report["gpu"])
    report["envs"] = {n:smoke_env(n) for n in ["Walker2d-v5","Humanoid-v5"]}
    ffmpeg = Path(imageio_ffmpeg.get_ffmpeg_exe())
    require(ffmpeg.is_file(), "missing ffmpeg")
    report["ffmpeg"] = subprocess.check_output([str(ffmpeg), "-version"], text=True).splitlines()[0]
    print(report["ffmpeg"])
    out = ROOT / "results" / "installation"
    out.mkdir(parents=True, exist_ok=True)
    counts = pd.DataFrame(report['envs']).T
    counts.to_csv(out / "environments.csv")
    fig,ax = plt.subplots(figsize=(5,2))
    ax.set_title("Environment check | Action dimensions")
    ax.barh(list(report['envs']),[x['action'][0] for x in report['envs'].values()])
    fig.tight_layout()
    fig.savefig(out / 'dimensions.png')
    plt.close(fig)
    logs = ROOT / "logs" / "_installation"
    with SummaryWriter(str(logs)) as writer:
        writer.add_scalar("install/cuda_ok",1,0)
        writer.add_scalar("install/envs_checked",len(report['envs']),0)
    events = EventAccumulator(str(logs)).Reload()
    require(events.Scalars('install/envs_checked')[-1].value == 2, "TensorBoard readback")
    report['tensorboard_readback']=True
    (out / "environment.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print('ENVIRONMENT OK. No training updates.')
if __name__ == '__main__':
    main()
