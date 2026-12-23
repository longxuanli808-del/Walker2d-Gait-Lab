"""Phase 3 renderer. Uses only the Python standard library.

build(Path("results"), Path("Replay.html")) embeds paired p3a<seed> and
p3b<seed> clips in a single document. build_live(Path("index.html")) embeds
the same artwork, polling manifest.json and fetching paired clips via HTTP.
Live manifests use {"pairs":[{"seed":101,"steps":[0,505600]}]}. An optional
"status":"done" ends polling. The single-arm input format is the AB trial's
native JSON format, not the combined two-arm player cache.
"""
from pathlib import Path
import argparse
import json
import math
import re

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / "b2" / "ab" / "art.js"
ARMS = ("a", "b")
SAFE_INT = 2**53 - 1


def _steps(root, arm, seed):
    directory = root / f"p3{arm}{seed}"
    if directory.is_symlink():
        raise ValueError(f"Unexpected link: {directory}")
    return {
        int(match.group(1)) for path in directory.glob("clip-*.json")
        if path.is_file() and not path.is_symlink()
        and (match := re.fullmatch(r"clip-(0|[1-9]\d*)\.json", path.name, re.ASCII))
    }


def manifest(root):
    """Return only shared numeric training steps of paired runs."""
    root = Path(root)
    seeds = sorted({
        int(m.group(1)) for d in root.iterdir() if d.is_dir() and not d.is_symlink()
        and (m := re.fullmatch(r"p3a(0|[1-9]\d*)", d.name, re.ASCII))
    })
    pairs = []
    for seed in seeds:
        shared = sorted(_steps(root, "a", seed) & _steps(root, "b", seed))
        if shared:
            if max(seed, shared[-1]) > SAFE_INT:
                raise ValueError("Seed or step cannot be represented exactly by JavaScript")
            pairs.append({"seed": seed, "steps": shared})
    return {"pairs": pairs}


def _clip(root, seed, arm, step):
    path = root / f"p3{arm}{seed}" / f"clip-{step}.json"
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError(f"Unexpected link: {path}")
    data = json.loads(path.read_bytes())
    frames = data["frames"]
    if (data["steps"] != step or data["fps"] != 25 or len(frames) != 200
            or data.get("task", "Walker2d-v5") != "Walker2d-v5"):
        raise ValueError(f"Incorrect time base, environment or step in {path}")
    def point(pair):
        return len(pair) == 2 and all(map(math.isfinite, pair))
    for i, f in enumerate(frames):
        if (f.get("sample", i * 5) != i * 5 or not point(f["hip"])
                or not point(f["shoulder"]) or len(f["legs"]) != 2
                or not all(len(l) == 4 and all(map(point, l)) for l in f["legs"])
                or not math.isfinite(f["speed"]) or not math.isfinite(f["tilt"])
                or not isinstance(f["episode"], int) or len(f["contact"]) != 2
                or not all(type(c) is bool for c in f["contact"])):
            raise ValueError(f"Unexpected sample {i} in {path}")
    return data


def _write(output, payload):
    template = (HERE / "template.html").read_text(encoding="utf8")
    art = ART.read_text(encoding="utf8")
    if "</script" in art.lower() or "window.drawAB=" not in art:
        raise ValueError("Unexpected renderer")
    bundle = json.dumps(payload, separators=(",", ":"), allow_nan=False,
                        ensure_ascii=True).replace("<", r"\u003c")
    text = template.replace("/*__ART__*/", art).replace("/*__BUNDLE__*/", bundle)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf8")
    return output


def build(root, output):
    root = Path(root)
    archive = manifest(root)
    if not archive["pairs"]:
        raise ValueError("No matching A/B pairs")
    clips = {}
    for pair in archive["pairs"]:
        seed = pair["seed"]
        for step in pair["steps"]:
            item = {arm: _clip(root, seed, arm, step) for arm in ARMS}
            if item["a"].get("seed") != item["b"].get("seed"):
                raise ValueError(f"Unpaired demonstration seeds at training seed {seed}, step {step}")
            clips[f"{seed}/{step}"] = item
    archive["clips"] = clips
    return _write(output, archive)


def build_live(output):
    return _write(output, None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    print(build_live(args.output) if args.live else build(args.root,args.output))
