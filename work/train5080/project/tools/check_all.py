"""Repeat the installation checks and keep a readable log independent of training."""
from datetime import datetime, timezone
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve():
    raise RuntimeError("Run this file using the project virtual environment")
os.chdir(ROOT)
logdir = ROOT / "logs" / "_installation"
logdir.mkdir(exist_ok=True, parents=True)
logpath = logdir / (datetime.now(timezone.utc).strftime("check-%Y%m%d-%H%M%SZ") + ".log")
with logpath.open("x", encoding="utf-8", buffering=1) as log:
    def emit(text):
        line = datetime.now(timezone.utc).strftime("%H:%M:%SZ  ") + text
        print(line, flush=True)
        print(line, file=log)

    def run(label, args):
        emit(label)
        with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding="utf-8", errors="replace") as proc:
            for line in proc.stdout:
                emit(line.rstrip())
            if proc.wait() != 0:
                emit("FAILED " + label)
                raise SystemExit(1)

    emit("Installation checks only. No training. UTC. " + logpath.name)
    run("GPU inventory", ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"])
    run("Dependencies", [sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "check"])
    for name in ("verify_env.py", "verify_video.py"):
        run(name, [sys.executable, "-I", "-X", "utf8", "-u", str(ROOT / "tools" / name)])
    emit("PASS. GPU computation, policy inference, physics, logging and video checks completed.")
