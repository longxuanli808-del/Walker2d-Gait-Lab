"""Resolve paired checkpoints solely from historical fit records."""

from pathlib import Path
from zipfile import ZipFile
import json

HERE = Path(__file__).resolve().parent
TRAIN = HERE.parents[1]
OUTPUT = TRAIN.parents[1] / "outputs/Train5080/Phase5-Fixed/Cases"
ARMS = {
    "R0": (17, 710002),
    "R3": (19, 710002),
    "T0": (20, 840001),
    "T1": (21, 840001),
    "F0": (19, 830002),
    "F1": (20, 830002),
}


def archive(n):
    return TRAIN / f"p4e{n}" / ("Verified-Results.zip" if n < 20 else "end.zip")


def record(arm):
    n, s = ARMS[arm]
    folder = f"results/p4e{n}/{s}/{arm}" if n < 20 else f"{s}/{arm}"
    return archive(n), folder


def checkpoints():
    result = {}
    for arm, (n, s) in ARMS.items():
        file, folder = record(arm)
        with ZipFile(file) as z:
            cfg = json.loads(z.read(f"{folder}/config.json"))
            ck = json.loads(z.read(f"{folder}/checkpoints.json"))[-1]
        assert cfg["seed"] == s and cfg["group"] == arm and cfg["steps"] == ck["steps"]
        result[arm] = {**ck, "path": f"checkpoints/p4e{n}/{s}/{arm}/step-{ck['steps']}"}
        if arm in ("R0", "R3"):
            src = cfg["checkpoint"]
            assert src["steps"] == 8000000 and cfg["source"] == "p4e07/cadence0-47401"
            base = {**src, "path": f"checkpoints/{cfg['source']}/step-{src['steps']}"}
            assert base == result.setdefault("source", base)
    return result


if __name__ == "__main__":
    (HERE / "checkpoints.json").write_text(json.dumps(checkpoints(), indent=2) + "\n")
