"""Build and verify the three selected development cases offline with Python 3.10+."""

import argparse
import csv
import io
import json
import statistics
from hashlib import sha256
from zipfile import ZipFile

from checkpoints import (
    ARMS,
    OUTPUT,
    HERE,
    TRAIN,
    record,
    checkpoints,
    archive,
)

ARCHIVE_SHA = {
    17: "fc58d9076f2f0c1970129889a85beff7a01767b3979e04717cd5281bb306c75b",
    19: "84fd0382c729eb3e8d7fd3443c3958e231bdd7293410e742380fe6e20801f1c5",
    20: "8fe8cfb48a9212eaedcf2ec8c2113d7cef80ad736ed9c12f0df0c040217869bd",
    21: "2455e77275f55f4a176a17002fc140938c93d0699b4449a1cde75a282ccbfdc3",
}
TRACKS = {
    "Rapid": ("R0", "R3", 711001),
    "Toe": ("T0", "T1", 840001),
    "Flight": ("F0", "F1", 831001),
}
KEYS = ("Symptom", "Evidence", "Change", "Verification", "Side effects")
HISTORY = {
    "Rapid": (
        "The walker took more than five steps per second with median foot separation under 30 cm at landing.",
        "All 20 matched control walks showed rapid short steps. Both arms continued the same 8-million-step policy for 4 million additional steps.",
        "The reward favored spaced strides and added credit for alternating loaded landings with forward separation rising from 14 to 30 cm.",
        "Both policies walked on 20 of 20 starts. The repair removed the target pattern in all 20 matches. Mean cadence fell from 5.10 to 3.95 steps/s and mean landing separation rose from 17.0 to 23.0 cm.",
        "Mean unsupported time rose from 1.67% to 10.56%.",
    ),
    "Toe": (
        "The walker repeatedly failed to lower a heel during loaded stance.",
        "All 20 matched control walks showed persistent toe support. Both arms trained from the same initialization for 8 million steps.",
        "The reward added a loaded heel-height term and one bounded credit per stance for lowering the heel across consecutive samples.",
        "Both policies walked on 20 of 20 starts. Persistent toe support fell from 20 to zero matched walks and mean heel height fell from 14.47 to 1.81 cm.",
        "Rapid short steps appeared in all 20 repaired walks and in zero controls.",
    ),
    "Flight": (
        "The walker spent too much time without support from either foot.",
        "Mean unsupported time was 18.35% across 20 matched control walks. Both arms trained from the same initialization for 8 million steps.",
        "The reward gradually introduced an additional penalty when neither foot carried at least 5% of body weight. The penalty reached 0.50 after 2 million steps.",
        "Both policies walked on 20 of 20 starts. Mean unsupported time fell to 0.31%.",
        "No matched walk showed rapid short steps, persistent toe support or hard landings in either arm.",
    ),
}


def digest(x):
    return sha256(x).hexdigest()


def pretty(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def table(path, h):
    raw = (OUTPUT.parents[1] / path).read_bytes()
    assert digest(raw) == h
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def inspect(arm, cp):
    n, s = ARMS[arm]
    path, k = record(arm)
    with ZipFile(path) as z:
        cfg, score, state, summary, marks = (
            json.loads(z.read(k + "/" + v + ".json"))
            for v in ("config", "score", "state", "summary", "checkpoints")
        )
    for v in (score, state, summary):
        assert (v["seed"], v["stage"], v["steps"]) == (s, arm, cp["steps"])
    assert summary["reloaded"] and state["status"] == "done"
    assert score["checkpoint"] == state["checkpoints"][-1] == marks[-1]
    assert dict(marks[-1], path=cp["path"]) == cp
    assert cfg["steps"] == cp["steps"] == (4_000_000 if arm[0] == "R" else 8_000_000)
    assert cfg["lr"] == (0.000075 if arm[0] == "R" else 0.0003)
    assert cfg["split"] == "development" and cfg["envs"] == 128
    assert (
        cfg["reward_arm"]
        == dict(
            R0="cadence0", R3="cadence3", T0="cadence1", T1="heel1", F0="cadence1", F1="flight1"
        )[arm]
    )
    if arm == "F1":
        assert cfg["ramp_steps"] == 2_000_000
    folder = TRAIN / f"p4e{n}" / "src" / dict(R="rapid", T="toe", F="flight")[arm[0]]
    files = {
        "R0": ["gait_reward.py"],
        "R3": ["gait_reward.py", "placement.py", "v3.py"],
        "T1": ["base_reward.py", "toe_reward.py"],
        "F1": ["gait_reward.py"],
    }.get(arm, ["base_reward.py"])
    hashes = {}
    for file in files:
        sha = digest((folder / file).read_bytes())
        assert sha == cfg["files"][file]
        hashes[(folder / file).relative_to(TRAIN).as_posix()] = sha
    rows = score["rows"]
    assert cfg["eval_starts"] == [r["start"] for r in rows] and len(rows) == 20
    assert len(set(r["initial_hash"] for r in rows)) == 20
    assert all(r["full"] and r["gait"] for r in rows)
    assert score["walking"] == 20
    metadata = dict(
        archive_member=k,
        archive=path.relative_to(TRAIN).as_posix(),
        reward_arm=cfg["reward_arm"],
        reward_files_sha256=hashes,
        initial_weights_sha256=state["initial"],
        trace_sha256=score["trace_sha256"],
        lr=cfg["lr"],
        environment_seed_base=cfg.get("reset_base", cfg.get("env_seed_start")),
        eval_starts=cfg["eval_starts"],
    )
    key = "first_rollout" if arm.startswith("T") else "common_rollout"
    metadata[key] = state[key]
    return metadata, rows


def compile_bundle():
    assert __debug__
    for n, h in ARCHIVE_SHA.items():
        assert digest(archive(n).read_bytes()) == h
    cks = checkpoints()
    assert cks == json.loads((HERE / "checkpoints.json").read_bytes())
    samples = table(
        "Phase4E21/Three-directions.csv",
        "514d9479dfada2831a23e887282d1de244b495dd1e2aad81047e3d8d2641f2d9",
    )
    pack = {"checkpoints.json": pretty(cks)}
    provenance = dict(
        root=".",
        model_suffix=".zip",
        norm_suffix=".pkl",
        archive_sha256=ARCHIVE_SHA,
        selection="Retrospective fixed cases",
        arms={},
        history_facts={},
    )
    for name, (control, repair, reset) in TRACKS.items():
        seed = ARMS[control][1]
        (ref,) = [r for r in samples if int(r["seed"]) == seed and r["track"] == name]
        assert ref["decision"] == "passed" and int(ref["matched_pairs"]) == 20
        sides = []
        for role, arm in [("control", control), ("repair", repair)]:
            meta, rows = inspect(arm, cks[arm])
            assert meta["environment_seed_base"] == reset and ARMS[arm][1] == seed
            provenance["arms"][arm] = meta
            key = "first_rollout" if name == "Toe" else "common_rollout"
            assert meta[key] == provenance["arms"][control][key]
            assert (
                meta["initial_weights_sha256"]
                == provenance["arms"][control]["initial_weights_sha256"]
            )
            for raw, field, factor in [
                ("step_hz", "cadence_hz", 1),
                ("placement_m", "placement_cm", 100),
                ("unloaded", "unsupported_pct", 100),
                ("post_speed", "speed_m_s", 1),
            ]:
                m = statistics.mean(r[raw] for r in rows) * factor
                assert abs(m - float(ref[role + "_" + field])) <= 0.0000051
            if name in ("Toe", "Flight"):
                heel = statistics.mean(r["heel_cm"] for r in rows)
                assert abs(heel - float(ref[role + "_heel_cm"])) <= 0.0000051
            for raw, field in [
                ("fast_short", "rapid_trials"),
                ("persistent_toe", "toe_trials"),
                ("hard_landing", "hard_landing_trials"),
            ]:
                if raw in rows[0]:
                    assert sum(bool(r[raw]) for r in rows) == int(ref[role + "_" + field])
            assert sum(r["symptom"] for r in rows) == (20 if role == "control" else 0)
            sides.append(rows)
        for a, b in zip(*sides, strict=True):
            assert (a["start"], a["initial_hash"]) == (b["start"], b["initial_hash"])
            assert abs(a["post_speed"] - b["post_speed"]) <= 0.20
        assert len(HISTORY[name]) == len(KEYS)
        facts = dict(zip(KEYS, HISTORY[name]))
        provenance["history_facts"][name] = facts
        pack[name + "-H.txt"] = (" ".join(facts.values()) + "\n").encode()
        pack[name + "-F.md"] = (
            "\n".join("**" + k + "**  " + v for k, v in facts.items()) + "\n"
        ).encode()
        lines = pack[name + "-F.md"].decode().splitlines()
        assert (
            " ".join(line.split("**  ", 1)[1] for line in lines)
            == pack[name + "-H.txt"].decode().strip()
        )
    pack["Provenance.json"] = pretty(provenance)
    pack["Readme.md"] = (HERE / "Readme.md").read_bytes()
    pack["SHA256.json"] = pretty({k: digest(v) for k, v in sorted(pack.items())})
    return pack


def main():
    if not __debug__:
        raise RuntimeError("Use Python without optimization to enable integrity checks.")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--write", action="store_true")
    write = args.parse_args().write
    if write:
        OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, data in compile_bundle().items():
        path = OUTPUT / name
        if write and not path.exists():
            with path.open("xb") as f:
                f.write(data)
        assert path.read_bytes() == data, name
    print(
        "Verified 7 checkpoint references, 6 policies, 120 archived trials, 60 matched starts and 3 equivalent history pairs."
    )


if __name__ == "__main__":
    main()
