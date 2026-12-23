"""Capture ten single-job PPO updates for comparison with B / 610001."""
from pathlib import Path
import json
import math
import os
import sys
import tempfile


def main():
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here / "rapid"))
    import job
    assert job.here == here / "rapid" and here.name == "p4e16"
    assert os.environ["USERNAME"].lower() == "local_runner"
    assert job.root == Path(".")
    assert Path(sys.prefix).resolve() == job.root / ".venv"
    out = job.root / "results" / here.name
    target = out / "probe.json"
    assert not any(p.is_symlink() or p.is_junction() for p in (target, *target.parents))
    out.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(target)

    os.chdir(job.root)
    from protocol import STAGES, STEPS
    from sample import publish
    from stable_baselines3 import PPO

    # Keep the production 8M schedule intact. Halt before collecting rollout 11,
    # after the trainer has recorded update 10 in the temporary metrics file.
    class ProbeComplete(Exception):
        pass

    collect = PPO.collect_rollouts

    def first_ten(model, *args, **kwargs):
        if model.num_timesteps == 64_000:
            raise ProbeComplete
        assert model.num_timesteps < 64_000
        return collect(model, *args, **kwargs)

    with tempfile.TemporaryDirectory(prefix="single-B-", dir=out) as scratch:
        job.out = Path(scratch)
        job.ck = job.out / "checkpoints"
        job.ck.mkdir()
        job.publish = publish
        job.stage, job.group, job.seed = "B", STAGES["B"], 610001
        job.name, job.mode, job.total = here.name, "replication", STEPS
        job.st = dict(run=job.name, stage=job.stage, seed=job.seed, pid=os.getpid(),
                      status="waiting", group=job.group, steps=0, total=job.total,
                      fps=0, clips=[], checkpoints=[], episodes=0, falls=0)
        job.record()
        PPO.collect_rollouts = first_ten
        try:
            job.run()
        except ProbeComplete:
            assert job.st["steps"] == 64_000 and job.st["iterations"] == 10
        else:
            raise RuntimeError("Missing probe stop at update 10")
        finally:
            PPO.collect_rollouts = collect

        keys = ("steps", "rollout_hash", "loss", "reward", "adam_steps")
        records = (job.out / "metrics.jsonl").read_text(encoding="utf8").splitlines()
        rows = [{k: r[k] for k in keys} for r in map(json.loads, records) if r["steps"]]
        assert len(rows) == 10
        for i, row in enumerate(rows, 1):
            assert row["steps"] == 6400 * i and row["adam_steps"] == 250 * i
            assert len(bytes.fromhex(row["rollout_hash"])) == 32
            assert math.isfinite(row["loss"]) and math.isfinite(row["reward"])
    publish(target, rows)
    print("Single-job probe complete. Saved ten updates to", target, flush=True)


if __name__ == "__main__":
    main()
