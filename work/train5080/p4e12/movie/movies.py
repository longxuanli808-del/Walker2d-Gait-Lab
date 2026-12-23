"""Generate exactly aligned MP4 previews from locally collected Walker2d rollouts."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
EXPORT = BASE / "b2/export"
NODE = EXPORT / "runtime/bin/node"
FF = next((EXPORT / "packages/imageio_ffmpeg/binaries").glob("ffmpeg-*"))
FFMPEG = [FF, "-hide_banner", "-nostdin", "-v", "error", "-xerror"]
OUT = BASE.parents[1] / "outputs/Train5080/Phase4E12"


def read(p):
    return json.loads(p.read_bytes())


def require(value, message):
    if not value:
        raise ValueError(message)


def clip_paths(run: str, step: int, end: int):
    root = BASE / run / "archive/results" / run
    require(read(root / "queue.json")["status"] == "done", "Run has not finished")
    clips, initial, frames = [], [], []
    for arm in (0, 1):
        group = f"heel{arm}"
        d = root / f"{group}-47401"
        state, config = read(d / "state.json"), read(d / "config.json")
        require(state["status"] == "done" and state["steps"] == end, "Incomplete training")
        require(config["group"] == config["reward_arm"] == group and config["run"] == run,
                "Arm metadata mismatch")
        require(config["seed"] == 47401 and config["task"] == "Walker2d-v5", "Wrong trial")
        require(config["checkpoint"]["steps"] == end - 8000000, "Wrong source step")
        require(step in state["clips"] and step in [c["steps"] for c in read(d / "checkpoints.json")],
                f"No saved clip and policy for {step}")
        initial.append(config["checkpoint"])
        file = d / f"clip-{step}.json"
        clip = read(file)
        require(clip["steps"] == step and clip["seed"] == 483000 and clip["task"] == config["task"],
                "This preview has the wrong start or step")
        require(len(clip["frames"]) == 200 and clip["fps"] == 25, "Expected 8 s at 25 fps")
        last_ep = 1
        for i, f in enumerate(clip["frames"]):
            require(f["sample"] == i * 5 and f["episode"] >= last_ep and f["episode"] <= clip["episodes"],
                    "Missing frame or invalid episode")
            last_ep = f["episode"]
            require(len(f["legs"]) == len(f["contact"]) == 2 and all(type(q) is bool for q in f["contact"]),
                    "Invalid left/right contact")
            require(all(math.isfinite(f[k]) for k in ["camera", "speed", "tilt"]), "Invalid telemetry")
            for leg in f["legs"]:
                require(len(leg) == 4 and leg[1] == leg[2], "Invalid ankle and rear endpoint")
                chain = [f["shoulder"], f["hip"], leg[0], leg[1], leg[3]]
                require(all(len(p) == 2 and all(map(math.isfinite,p)) for p in chain), "Invalid pose")
                require(all(abs(math.dist(a,b)-length) < .0001 for a,b,length in
                            zip(chain,chain[1:],(.4,.45,.5,.2))), "Incorrect limb lengths")
        clips.append(file)
        frames.append(clip["frames"])
    require(initial[0] == initial[1] and frames[0][0] == frames[1][0], "Unmatched starts")
    if step == end - 8000000:
        require(frames[0] == frames[1], "Shared policy previews diverge")
    return clips


def verify(file: Path):
    result = subprocess.run(
        [*FFMPEG, "-i", file, "-map", "0:v:0", "-progress", "pipe:1", "-f", "null", "-"],
        capture_output=True, check=True, text=True, timeout=120)
    n = [int(i[6:]) for i in result.stdout.splitlines() if i.startswith("frame=")]
    require(n and n[-1] == 200, f"Expected 200 decoded frames in {file.name}")


def render(run, step, end, dest, temp):
    files = clip_paths(run, step, end)
    filename = f"Phase4E{run[-2:]}-Replay-{step//1000000}M.mp4"
    path = temp / filename
    renderer = [NODE, HERE / "render.cjs", *files, run]
    encoder = [
        *FFMPEG, "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", "1920x1080",
        "-framerate", "25", "-i", "pipe:0", "-an", "-vf",
        "scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p",
        "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
        "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "15",
        "-movflags", "+faststart", "-metadata", f"title=Walker2d | Phase 4E.{run[-2:]} | +{step//1000000}M",
        "-metadata", "comment=Simultaneous 8 s previews at 25 fps, preview seed 483000. Independent episode resets. Step counts begin at C.", path]
    with subprocess.Popen(renderer, stdout=subprocess.PIPE) as stream:
        try:
            subprocess.run(encoder, stdin=stream.stdout, check=True, timeout=180)
        finally:
            stream.stdout.close()
        require(stream.wait(timeout=10) == 0, "Rendering failed")
    verify(path)
    dest.mkdir(parents=True, exist_ok=True)
    path.replace(dest / filename)
    print("Verified", dest / filename, "200 frames at 25 fps", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--qa", action="store_true", help="Use Phase 4E.11 locally for verification only")
    cli.add_argument("--final-only", action="store_true", help="Omit the matching start preview")
    args = cli.parse_args()
    run, end = ("p4e11", 18000000) if args.qa else ("p4e12", 26000000)
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        tmp = Path(temp)
        dest = tmp / "qa" if args.qa else OUT
        for step in ([end] if args.final_only else [end, end - 8000000]):
            render(run, step, end, dest, tmp)
        if args.qa:
            print("QA complete. Test MP4s will be removed.", flush=True)
        else:
            subprocess.run([*FFMPEG, "-ss", "4.64", "-i", dest / "Phase4E12-Replay-26M.mp4",
                            "-frames:v", "1", "-y", HERE / "preview-26M.png"], check=True)


if __name__ == "__main__":
    main()
