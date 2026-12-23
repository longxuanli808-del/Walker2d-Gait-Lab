"""Resolve the archived A/B inputs locally for metrics.py and replay.py."""
import json
from pathlib import Path

home = Path(__file__).resolve().parent
dest = home.parents[3] / "outputs" / "Train5080" / "AB"
store = dest / "AB-records"
data = dest / "player" / "data"
run = "b2ab01"


def state():
    return json.loads((data / "state.json").read_bytes())
