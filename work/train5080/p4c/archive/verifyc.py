"""Offline Phase 4C cadence and impact check using only the Python standard library.

Run python verifyc.py PATH_TO_EXTRACTED_ARCHIVE. Only scored bundles are checked.
This verifies consistency, not authenticity, and never unpickles model files.
"""
import argparse
import ast
from array import array
import hashlib
import itertools
import json
import math
from statistics import median
from pathlib import Path
import sys
import zipfile

CASES = {"cadence": ("switch_hz", 5.0), "impact": ("peak20_bw", 4.0)}
CHECKS = ('pace','upright','ground','balanced','alternating','low_slip','rate_ok',
          'load_ok','lead_ok','symmetry_ok','clearance_ok','gait')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(row, field, expected, tol=1e-8):
    require(field in row, f"Missing {field}")
    actual = row[field]
    if isinstance(expected, float):
        ok = type(actual) in (float, int) and math.isclose(actual, expected, abs_tol=tol, rel_tol=1e-9)
    else:
        ok = type(actual) is type(expected) and actual == expected
    require(ok, f"{field} recorded {actual!r}, reconstructed {expected!r}")


def floats(bundle, name, shape):
    """Read the exact little-endian float32 format produced by the capture script."""
    entry = bundle.getinfo(name + ".npy")
    size = 4 * math.prod(shape)
    require(entry.file_size <= size + 65545, f"Oversized array {name}")
    data = bundle.read(entry)
    require(data[:8] == b"\x93NUMPY\x01\x00", f"Unsupported NPY format for {name}")
    offset = 10 + int.from_bytes(data[8:10], "little")
    meta = ast.literal_eval(data[10:offset].decode("ascii").strip())
    require(meta == {"descr": "<f4", "fortran_order": False, "shape": shape}
            and len(data) == offset + size, f"Invalid header or size for {name}")
    values = array("f")
    values.frombytes(data[offset:])
    if sys.byteorder == "big":
        values.byteswap()
    require(all(map(math.isfinite, values)), f"Nonfinite value in {name}")
    return values


def filtered(flags, minimum):
    """Keep the whole duration of each sufficiently long contiguous event."""
    for flag, group in itertools.groupby(flags):
        count = sum(1 for _ in group)
        yield from itertools.repeat(flag and count >= minimum, count)


def longest(flags):
    return max((sum(1 for _ in group) for flag, group in itertools.groupby(flags) if flag), default=0)


def peak20_bw(right, left):
    """Raw normal foot force, including short impacts, over every 20 ms window.

    Inputs are the 7 s post-warmup traces in units of body weight. Read the
    float32 samples as Python float (binary64). Direct sums over 3491 windows
    avoid reusing the trainer's rolling-window implementation.
    """
    require(len(right) == len(left) == 3500, "Expected 3500 post-warmup samples per foot")
    loads = [r + l for r, l in zip(right, left)]
    return max(math.fsum(loads[i:i+10]) for i in range(len(loads)-9)) / 10


def target_event(case, metrics):
    """Return None when the episode has no valid pace-matched endpoint."""
    if not (metrics["eligible"] and metrics["pace"]):
        return None
    key, limit = CASES[case]
    return metrics[key] > limit


def contact_scores(feet, slip_speeds, gate):
    # Four samples of load, ten of exclusive support, forty of sustained slip at 500 Hz.
    stance = [list(filtered((v >= gate for v in loads), 4)) for loads in feet]
    pattern = [int(a) - int(b) for a, b in zip(*stance)]
    air = [not a and not b for a, b in zip(*stance)]
    changes = previous = 0
    for foot, vals in itertools.groupby(pattern):
        if foot and sum(1 for _ in vals) >= 10:
            changes += int(previous == -foot)
            previous = foot
    sliding = []
    for loaded, velocities in zip(stance, slip_speeds):
        valid = []
        duration = 0
        for support, speed in zip(loaded, velocities):
            duration = duration + 1 if support else 0
            valid.append(duration > 10 and speed > .2)
        sliding.append(list(filtered(valid, 40)))
    slip = [a or b for a, b in zip(*sliding)]
    n = len(air)
    return dict(unloaded=sum(air)/n, both=sum(a and b for a, b in zip(*stance))/n,
                single=sum(bool(i) for i in pattern)/n, switches=changes, switch_hz=changes/7,
                slip_fraction=sum(slip)/n, slip_max_s=longest(slip)/500,
                peak_unloaded_s=longest(air)/500)


def recompute(p, f, gate=.05):
    # Control positions include the initial state. Use q[125] for displacement
    # and the next 875 right endpoints for angle statistics after the warmup.
    distance = p[-9] - p[9*125]
    angles = [math.degrees(v) for v in p[9*126+2::9]]
    speed = distance / 7
    tilt = math.fsum(map(abs, angles))/875
    right, left, vr, vl, other = [f[500*5+k::5] for k in range(5)]
    r, l = math.fsum(right), math.fsum(left)
    total = r + l
    minor = min(r, l)/total if total else None
    velocity = math.fsum(a*b for foot, v in ((right, vr), (left, vl))
                         for a, b in zip(foot, v))
    eligible = speed >= .5 and total >= 1750
    reason = "low progress" if speed < .5 else ("eligible" if eligible else "insufficient foot load")
    windows = []
    for start in range(0, 2501, 250):
        a = math.fsum(right[start:start+1000])
        b = math.fsum(left[start:start+1000])
        windows.append((b if r >= l else a)/(a+b) if a+b >= 500 else 1.)

    def run_length(bound):
        return longest(x <= bound + 1e-9 for x in windows)

    def unilateral(global_bound, window_bound):
        return minor is not None and minor <= global_bound + 1e-9 and run_length(window_bound) >= 3

    direction = unilateral(.15, .10)
    stats = contact_scores((right, left), (vr, vl), gate)
    tests = dict(pace=1 <= speed <= 1.6, upright=tilt <= 10, ground=stats["unloaded"] <= .1,
                 balanced=minor is not None and minor >= .3, alternating=stats["switches"] >= 7,
                 low_slip=stats["slip_fraction"] <= .1)
    return dict(post_distance=distance, post_speed=speed, tilt_deg=tilt,
                peak20_bw=peak20_bw(right, left),
                signed_mean_deg=math.fsum(angles)/875, forward20=sum(x > 20 for x in angles)/875,
                height_min=min(p[9*125+1::9]), right_load=r/total if total else None,
                left_load=l/total if total else None, minor=minor, mean_bw=total/3500,
                other_bw=math.fsum(other)/3500, slip_weighted_m_s=velocity/total if total else None,
                dominant="R" if r >= l else "L", n_windows=len(windows),
                consecutive_windows=run_length(.1), directional=direction,
                loose=unilateral(.20, .15), strict=unilateral(.10, .05),
                unilateral=direction if eligible else None, reason=reason, eligible=eligible,
                gait=eligible and all(tests.values()), **tests, **stats)


def true_intervals(mask):
    offset = 0
    for on, samples in itertools.groupby(mask):
        stop = offset + sum(1 for _ in samples)
        if on:
            yield offset, stop
        offset = stop


def geometry(p):
    """Recover horizontal separation and lower capsule edges from saved positions."""
    gaps, floor = [], [[], []]
    for i in range(125, 1000):
        q = p[i*9:i*9+9]
        hx, hz = q[0] - .2*math.sin(q[2]), q[1] - .2*math.cos(q[2])
        centers = []
        for k in range(2):
            theta = q[2] - q[3+3*k]
            tx = hx - .45*math.sin(theta)
            tz = hz - .45*math.cos(theta)
            theta -= q[4+3*k]
            ax, az = tx - .5*math.sin(theta), tz - .5*math.cos(theta)
            theta -= q[5+3*k]
            toe_x, toe_z = ax + .2*math.cos(theta), az - .2*math.sin(theta)
            centers.append(.5*(ax+toe_x))
            floor[k].append(min(az, toe_z)-.06)
        gaps.append(centers[0]-centers[1])
    return gaps, floor


def stride_metrics(p, f):
    """Reconstruct the foot center, lower capsule edge and strike times independently."""
    gaps, floor = geometry(p)
    right = sum(x>0 for x in gaps)/875
    left = sum(x<0 for x in gaps)/875
    last = count = 0
    for sign, items in itertools.groupby((1 if x >= .10 else -1 if x <= -.10 else 0) for x in gaps):
        if sign and sum(1 for _ in items) >= 5:
            count += int(sign == -last)
            last = sign
    lead = count >= 7 and min(right, left) >= .25
    placements, peaks = [[], []], [[], []]
    for k in range(2):
        blocks = []
        for a,b in true_intervals(value >= .05 for value in f[2500+k::5]):
            if b-a < 4:
                continue
            if blocks and a-blocks[-1][1] < 20:
                blocks[-1][1] = b
            else:
                blocks.append([a,b])
        previous = None
        for a,b in blocks:
            if b-a < 10:
                continue
            if previous is not None:
                peaks[k].append(max(floor[k][math.ceil(previous/4):math.ceil(a/4)]))
                i,u = divmod(a,4)
                gap = (gaps[i]*(4-u)+gaps[i+1]*u)/4
                placements[k].append(gap if k == 0 else -gap)
            previous = b
    sr,sl = (median(x) if x else None for x in placements)
    cr,cl = (median(x) if x else None for x in peaks)
    ratio = abs(sr-sl)/((sr+sl)/2) if (sr or 0)>0 and (sl or 0)>0 else None
    def mostly(values, limit):
        return all(len(side)>=3 and sum(x>=limit for x in side)/len(side) >= .75 for side in values)
    symmetric = mostly(placements, .10) and min(sr,sl)>=.15 and ratio is not None and ratio<=.25
    lifted = mostly(peaks,.01) and min(cr,cl)>=.02
    return dict(right_ahead=right, left_ahead=left, lead_changes=count,
                strikes_r=len(placements[0]), strikes_l=len(placements[1]),
                step_r=sr, step_l=sl, step_asym=ratio, clear_r=cr, clear_l=cl,
                lead_ok=lead, symmetry_ok=symmetric, clearance_ok=lifted,
                stride_ok=lead and symmetric and lifted)


def verify_episode(bundle, row, case):
    key = str(row["start"])
    n = row["steps"]
    require(type(n) is int and 1 <= n <= 1000, "Invalid episode length")
    p = floats(bundle, "p"+key, (n+1, 9))
    f = floats(bundle, "f"+key, (n*4, 5))
    v = floats(bundle, "v"+key, (n+1, 9))
    u = floats(bundle, "a"+key, (n, 6))
    rewards = floats(bundle, "r"+key, (n,))
    require(min(f) >= 0, "Negative load or slip speed")
    same(row, "truncated", n == 1000)
    same(row, "full", n == 1000 and not row["terminated"])
    require(row["terminated"] or row["truncated"], "No terminal event")
    same(row, "seconds", n*.008)
    same(row, "stock_return", math.fsum(rewards), .001)
    same(row, "distance", p[-9]-p[0], 1e-5)
    same(row, "speed", (p[-9]-p[0])/(n*.008), 1e-5)
    same(row, "effort", math.fsum(x*x for x in u)/n, 5e-6)
    same(row, "angle", math.degrees(math.fsum(map(abs, p[11::9]))/n), 1e-5)
    if not row["full"]:
        require(row.get("signed_mean_deg") is None, "Signed lean on an incomplete episode")
        require(row.get("peak20_bw") is None, "Impact score on an incomplete episode")
        metrics = dict(eligible=False, reason="early termination", legacy_gait=False, stride_ok=False, unilateral=None)
        metrics.update(dict.fromkeys(CHECKS, False))
    else:
        metrics = recompute(p, f)
        metrics.update(stride_metrics(p,f))
        metrics.update(legacy_gait=metrics['gait'], rate_ok=metrics['switch_hz']<=5,
                       load_ok=metrics['peak20_bw']<=4)
        metrics['gait'] = metrics['legacy_gait'] and all(metrics[k] for k in CHECKS[:-1])
        for pct in (3, 10):
            if f"flight_{pct}" in row or f"gait_{pct}" in row:
                alt = recompute(p, f, pct/100)
                for field, source in ((f"flight_{pct}", "unloaded"), (f"gait_{pct}", "gait")):
                    if field in row:
                        metrics[field] = alt[source]
    for field, value in metrics.items():
        same(row, field, value, 1e-5 if field == "signed_mean_deg" else 1e-8)
    same(row, "symptom", target_event(case, metrics))
    return hashlib.sha256(p[:9].tobytes()+v[:9].tobytes()).digest()


def verify_bundle(trace, meta, scores, initial):
    require(hashlib.sha256(trace.read_bytes()).hexdigest() == meta["sha256"], "SHA-256 mismatch")
    require(trace.stem == meta["label"], "Trace label mismatch")
    case = meta["group"][:-1]
    require(case in CASES and meta["group"][-1] in "01", "Unknown case or arm")
    for field in ("label", "train_seed", "group", "steps", "starts", "checkpoint"):
        if field in scores and field in meta:
            same(scores, field, meta[field])
    starts = meta["starts"]
    require(starts and len(set(starts)) == len(starts), "Empty or duplicate starts")
    raw = meta["episodes"]
    rows = scores["episodes"]
    require([r["start"] for r in raw] == starts == [r["start"] for r in rows], "Start order mismatch")
    expected = {f"{kind}{s}.npy" for s in starts for kind in "pfvar"}
    with zipfile.ZipFile(trace) as bundle:
        names = bundle.namelist()
        require(len(names) == len(expected) and set(names) == expected, "Unexpected array set")
        for base, row in zip(raw, rows):
            try:
                for field, value in base.items():
                    same(row, field, value)
                key = row["start"]
                state = (row["initial_hash"], verify_episode(bundle, row, case))
                require(initial.setdefault(key, state) == state, "Inconsistent initial state")
            except Exception as exc:
                raise ValueError(f"Start {row['start']}: {exc}") from exc
    return len(rows)


def check_summary(path, scored):
    """Check the paired denominators and fixed decision gates whenever results exist."""
    if not path.is_file():
        return 0
    data = json.loads(path.read_bytes())
    verified = 0
    validation = {case: {} for case in CASES}
    seen = set()
    plan = [(stage, case, offset+i) for stage, offset in
            (('pilot',7200),('validation',8200),('validation',9200))
            for i,case in enumerate(CASES,1)]
    for index,pair in enumerate(data["results"]):
        case, seed, steps = pair["case"], pair["seed"], pair["steps"]
        require(index<len(plan) and (pair['stage'],case,seed)==plan[index], "Unexpected pair order")
        require(case in CASES, f"Unknown case {case}")
        require((pair["stage"], steps) in (("pilot", 2000000), ("validation", 10000000)),
                "Unexpected stage or training budget")
        key = (case, seed)
        require(key not in seen, f"Duplicate pair {key}")
        seen.add(key)
        arms = [scored.get((case+suffix, seed, steps)) for suffix in "01"]
        if any(arm is None for arm in arms):
            continue
        a, b = arms
        require(len(a) == len(b) == 20, f"Expected 20 starts for {key}")
        require([x["start"] for x in a] == [x["start"] for x in b], f"Unequal starts for {key}")
        base = (210000 if pair['stage']=='pilot' else 220000) + 100*int(case=='impact')
        require([x['start'] for x in a] == list(range(base,base+20)), f"Unexpected starts for {key}")
        for label, arm in zip(("R0", "R1"), arms):
            same(pair[label], "checks", {k:sum(x[k] for x in arm) for k in CHECKS})
            selected = [x for x in arm if x["eligible"] and x["pace"]]
            counts = dict(total=len(arm), full=sum(x["full"] for x in arm),
                          pace_n=len(selected), symptom_n=sum(x["symptom"] for x in selected),
                          walking=sum(x["gait"] for x in arm))
            for field, count in counts.items():
                same(pair[label], field, count)
            for dst, src in (("speed", "post_speed"), ("signed_mean_deg", "signed_mean_deg"),
                             ("abs_tilt_deg", "tilt_deg"), ("unloaded", "unloaded"),
                             ("minor", "minor"), ("switch_hz", "switch_hz"), ("slip", "slip_fraction")):
                avg = math.fsum(x[src] for x in selected)/len(selected) if selected else None
                same(pair[label], dst, avg)
            if "peak20_bw" in pair[label]:
                avg = math.fsum(x["peak20_bw"] for x in selected)/len(selected) if selected else None
                same(pair[label], "peak20_bw", avg)
        matched = [(x, y) for x, y in zip(a, b) if x["eligible"] and y["eligible"]
                   and x["pace"] and y["pace"] and abs(x["post_speed"]-y["post_speed"]) <= .20]
        n = len(matched)
        h0 = sum(x["symptom"] for x, _ in matched)
        h1 = sum(y["symptom"] for _, y in matched)
        same(pair, "matched", n)
        same(pair, "starts", [x["start"] for x, _ in matched])
        same(pair, "R0_hits", h0)
        same(pair, "R1_hits", h1)
        gates = dict(matched=n >= 10, observed=bool(n and h0/n >= .30),
                     resolved=bool(n and h1/n <= .10), walking=sum(x["gait"] for x in b) >= 16)
        same(pair, "gates", gates)
        same(pair, "passed", all(gates.values()))
        if pair["stage"] == "validation":
            validation[case][seed] = all(gates.values())
        verified += 1
    if verified == len(data["results"]):
        for case, trials in validation.items():
            require(len(trials) <= 2, f"Unexpected number of validation seeds for {case}")
            decision = "PENDING"
            if len(trials) == 2:
                decision = "QUALIFIED" if all(trials.values()) else "NOT QUALIFIED"
            same(data["verdict"], case, decision)
    return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    root = parser.parse_args().archive
    require((root/"results").is_dir(), f"Missing results directory under {root}")
    initial = {}
    episodes = bundles = pending = pairs = 0
    for folder in sorted((root/"results").glob("*/diagnostics")):
        scored = {}
        suffix = ".scores.json"
        candidates = {f.stem for f in folder.glob("*.npz")}
        candidates.update(f.name[:-len(suffix)] for f in folder.glob("*"+suffix))
        for label in sorted(candidates):
            trace = folder/(label+".npz")
            meta = folder/(label+".json")
            scores = folder/(label+suffix)
            if not all(f.is_file() for f in (trace, meta, scores)):
                pending += 1
                print(f"Skipped incomplete bundle {folder.parent.name}/{label}")
                continue
            try:
                record, summary = json.loads(meta.read_bytes()), json.loads(scores.read_bytes())
                episodes += verify_bundle(trace, record, summary, initial)
                job = (record["group"], record["train_seed"], record["steps"])
                require(job not in scored, f"Duplicate scoring job {job}")
                scored[job] = summary["episodes"]
            except Exception as exc:
                raise SystemExit(f"FAILED {folder.parent.name}/{label}: {exc}") from exc
            bundles += 1
        pairs += check_summary(folder.parent/"results.json", scored)
    print(f"Verified {bundles} scored bundles, {episodes} episodes, {len(initial)} distinct starts. "
          f"Checked {pairs} paired summaries. Skipped {pending} incomplete bundles.")
    require(pairs*2 == bundles, 'A scored arm has no paired summary.')
    if not bundles:
        raise SystemExit("No complete scored bundles were available for verification.")


if __name__ == "__main__":
    main()
