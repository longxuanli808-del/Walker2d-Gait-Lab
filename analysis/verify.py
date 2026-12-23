"""Check Walker2d score-level results and the archived descriptive analysis.

Run with Python 3.10+ in a copy containing data/. Only the standard library is
used. With the external research runner, verify the reported primary results and
emit a proof tied to that runner's input hashes and nonce. Otherwise write
audit.json, checking results.json too if it exists. No policy or network access.
"""
import csv
import hashlib
import json
import math
import os
import re
import statistics as stat
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
# Pin the unmodified archive ledger. All per-arm score digests are stored in it.
LEDGER_SHA256 = "8f2b264705408b8075e86b26f108ec6c8173be953a06be1440a0b0d0f543f5c0"
# Training seed, new steps per arm, first held-out start.
DESIGN = {
    "Rapid": (710002, 12_000_000, 68_010_000),
    "Toe": (840001, 10_000_000, 68_020_000),
    "Flight": (830002, 10_000_000, 66_030_000),
}
ARMS = "UCHF"
ORDERS = ("slow-first", "fast-first")
COUNTS = ("trials", "valid", "falls", "other_invalid", "target_events", "joint")
METRICS = {
    "Rapid": {"cadence_hz": ("step_hz", 1, "Hz"),
              "placement_cm": ("placement_m", 100, "cm")},
    "Toe": {"loaded_heel_cm": ("heel_cm", 1, "cm"),
            "high_heel_pct": ("heel_high_fraction", 100, "%"),
            "missed_lowering_pct": ("no_lower", 100, "%")},
    "Flight": {"unsupported_pct": ("unloaded", 100, "%"),
               "longest_ms": ("peak_unloaded_s", 1000, "ms")},
}
STATS = {"min": min, "max": max, "mean": stat.mean, "median": stat.median}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    require(not path.is_symlink(), "Unsafe output path")
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def table(filename, *index):
    rows = {}
    with (DATA / filename).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        require(len(set(reader.fieldnames)) == len(reader.fieldnames), filename)
        for row in reader:
            key = tuple(row[i] for i in index)
            require(key not in rows and None not in row and None not in row.values(),
                    f"{filename} contains a duplicate or malformed row {key}")
            rows[key] = row
    return rows


def compare_table(filename, keys, expected):
    """Compare all rows and columns, preserving blanks outside each case."""
    observed = table(filename, *keys)
    require(observed.keys() == expected.keys(), f"{filename} key mismatch")
    columns = set().union(*(r.keys() for r in expected.values()))
    for key, row in observed.items():
        require(columns == row.keys(), f"{filename} field mismatch")
        for col, text in row.items():
            want = expected[key].get(col)
            if isinstance(want, float):
                # The archive exports to nine places after the decimal.
                ok = math.isclose(float(text), want, rel_tol=0, abs_tol=5.01e-10)
            else:
                ok = text == ("" if want is None else str(want))
            require(ok, f"{filename} {key} {col}: {text!r} vs {want!r}")


def assert_fields(row, values, context):
    for k, v in values.items():
        require(k in row and type(row[k]) is type(v) and row[k] == v,
                f"{context} {k} mismatch, expected {v!r}")


def gait(case, x):
    """Reconstruct the walking rule from the archived trial measurements."""
    require(x["full"] == (x["steps"] == 1000 and x["truncated"] and not x["terminated"]),
            "Completion flag mismatch")
    if not x["full"]:
        require(x["terminated"], "Unclassified partial trial")
        return False, "fall"

    # These are summaries over the seven seconds after the warm-up.
    require(math.isclose(x["post_speed"], x["post_distance"] / 7), "Pace mismatch")
    require(math.isclose(x["single"] + x["both"] + x["unloaded"], 1), "Contact totals")
    require(math.isclose(x["switch_hz"], x["switches"] / 7), "Switch frequency")
    enough = min(x["strikes_r"], x["strikes_l"]) >= 3
    forward = enough and min(x["forward_share_r"], x["forward_share_l"]) >= .75
    a, b = x["step_r"], x["step_l"]
    symmetry = forward and min(a, b) > 0 and 2 * abs(a - b) / (a + b) <= .25
    landed = min(x["landings_r"], x["landings_l"]) >= 3
    if landed:
        hz = (x["landings_r"] + x["landings_l"] - 1) / x["step_span_s"]
        require(math.isclose(x["step_hz"], hz, rel_tol=1e-12), "Landing frequency")
    # Only medians and the clearance flag are archived here. The proportion of
    # swings that clear 1 cm must rely on the recorded swing-level test.
    clearance = enough and min(x["clear_r"], x["clear_l"]) >= .02 and x["clearance_ok"]
    flags = {
        "pace": 1 <= x["post_speed"] <= 1.6,
        "upright": x["tilt_deg"] <= 10,
        "balanced": min(x["right_load"], x["left_load"]) >= .30,
        "alternating": x["switch_hz"] >= 1,
        "low_slip": x["slip_fraction"] <= .10,
        "drag_ok": max(x["drag_l_s"], x["drag_r_s"]) < .120,
        "period_ok": landed and x["period_cv"] <= .30 and x["step_span_s"] >= 5,
        "lead_ok": min(x["right_ahead"], x["left_ahead"]) >= .25 and x["lead_changes"] >= 7,
        "symmetry_ok": symmetry,
        "clearance_ok": clearance,
    }
    if case == "Flight":
        flags["ground"] = x["unloaded"] <= .20
    eligible = x["post_speed"] >= .5 and x["mean_bw"] >= .5
    assert_fields(x, dict(flags, eligible=eligible), x["start"])
    failed = [k for k, v in flags.items() if not v]
    valid = eligible and not failed
    return valid, "" if valid else ("|".join(failed) or x["reason"])


def target(case, x):
    if case == "Rapid":
        return x["step_hz"] > 5 and x["placement_m"] < .30
    if case == "Toe":
        for side in "rl":
            stances = x[f"stances_{side}"]
            misses = x[f"missed_lower_{side}"]
            require(stances >= 3 and 0 <= misses <= stances, "Invalid stance counts")
            require(x[f"no_lower_{side}"] == misses / stances, "Stance share mismatch")
        ratio = max(x["no_lower_r"], x["no_lower_l"])
        require(x["no_lower"] == ratio, "Toe fraction mismatch")
        return ratio >= .80
    return x["unloaded"] > .10


def trial(case, arm, seed, x):
    valid, failure = gait(case, x)
    event = target(case, x) if valid else None
    speed_ok = x["full"] and x["mae_m_s"] <= .15 and x["response_m_s"] >= .15
    joint = speed_ok and valid and event is False
    assert_fields(x, dict(gait=valid, symptom=event, meets_speed=speed_ok,
                          tracking=speed_ok and valid, maintained=valid and event is False,
                          joint=joint), (case, arm, x["start"]))
    r = dict(case=case, arm=arm, seed=seed, start=x["start"], order=ORDERS[x["order"]],
             full=x["full"], gait=valid, failure=failure, target_event=event, joint=joint,
             speed_mae_m_s=x["mae_m_s"], speed_gap_m_s=x["response_m_s"],
             initial_hash=x["initial_hash"])
    for name, (source, scale, _) in METRICS[case].items():
        v = x.get(source)
        require((v is None and not valid) or (v is not None and math.isfinite(v)), name)
        r[name] = None if v is None else v * scale
    return r


def summarize(rows):
    good = [x for x in rows if x["gait"]]
    n = len(good)
    falls = sum(x["failure"] == "fall" for x in rows)
    joint = sum(x["joint"] for x in rows)
    events = sum(x["target_event"] is True for x in good)
    if n < 16 or any(x["target_event"] is None for x in good):
        decision = "unassessable"
    elif events <= .10 * n:
        decision = "maintained"
    elif events >= .30 * n:
        decision = "recurrent"
    else:
        decision = "ambiguous"
    return dict(trials=len(rows), valid=n, falls=falls, other_invalid=len(rows)-falls-n,
                target_events=events, joint=joint, decision=decision,
                passed=decision == "maintained" and joint >= 16)


def contrasts(case, panels):
    """Match by start, then restrict to common valid walks for this endpoint."""
    out = {}
    for pair in ("F-C", "F-H", "C-U", "F-U", "H-U", "H-C"):
        a, b = pair.split("-")
        for order in ("both", *ORDERS):
            common = [(x, panels[b][i]) for i, x in panels[a].items()
                      if order == "both" or x["order"] == order]
            valid = [(x, y) for x, y in common if x["gait"] and y["gait"]]
            for name, (_, _, unit) in METRICS[case].items():
                values = [x[name] - y[name] for x, y in valid]
                out[case, pair, order, name] = dict(
                    case=case, contrast=pair, order=order, metric=name, paired_valid=len(valid),
                    excluded=len(common) - len(valid), unit=unit, delta_unit="pp" if unit == "%" else unit,
                    reference_mean=stat.mean(y[name] for _, y in valid),
                    comparison_mean=stat.mean(x[name] for x, _ in valid),
                    higher=sum(d > 0 for d in values), same=values.count(0),
                    lower=sum(d < 0 for d in values),
                    **{f"{key}_change": fn(values) for key, fn in STATS.items()})
    return out


def arm_details(panel, rows):
    """Check extra summaries from the separate analysis if reported."""
    valid = [x for x in rows if x["gait"]]
    flags = Counter()
    for x in valid:
        markers = dict(fast_short=target("Rapid", x), persistent_toe=target("Toe", x),
                       excess_flight=target("Flight", x), hard_landing=x["landing_bw"] > 4)
        assert_fields(x, markers, x["start"])
        flags.update(markers)
    walks = [x for x in panel.values() if x["gait"]]
    return dict(
        order_joint={o: sum(x["joint"] for x in panel.values() if x["order"] == o)
                     for o in ORDERS},
        valid_means={k: stat.mean(x[k] for x in walks)
                     for k in ("speed_mae_m_s", "speed_gap_m_s")},
        failure_reasons=dict(Counter(x["failure"] for x in panel.values() if x["failure"])),
        flags_on_valid=dict(flags))


def paired_details(trials, pairs):
    """Count gains and losses over all starts, metric deltas over common walks."""
    successful = defaultdict(set)
    for x in trials.values():
        if x["joint"]:
            successful[x["case"], x["arm"]].add(x["start"])
    out = {}
    for (case, pair, order, metric), row in pairs.items():
        if order != "both":
            continue
        a, b = pair.split("-")
        first, second = successful[case, a], successful[case, b]
        p = out.setdefault(case + "-" + pair, dict(
            both=len(first & second), gain=len(first - second), loss=len(second - first),
            neither=20 - len(first | second), paired_valid=row["paired_valid"], differences={}))
        p["differences"][metric] = dict(mean_delta=row["mean_change"], higher=row["higher"],
                                         lower=row["lower"], ties=row["same"])
    return out


def compare_detail(value, expected, name):
    if isinstance(expected, dict):
        require(isinstance(value, dict) and value.keys() == expected.keys(), name + " schema")
        for k, v in expected.items():
            compare_detail(value[k], v, name + "." + k)
    elif isinstance(expected, float):
        # A difference of two nine-place CSV values may lose up to 1e-9.
        require(type(value) in (int, float) and math.isclose(
            expected, value, abs_tol=1.01e-9, rel_tol=0), f"{name} value mismatch")
    else:
        require(type(value) == type(expected) and value == expected, f"{name} value mismatch")


def recalculate(reported=None):
    require(sha(DATA / "Sources.csv") == LEDGER_SHA256, "Ledger changed")
    sources = table("Sources.csv", "case", "arm")
    require(sources.keys() == {(c, a) for c in DESIGN for a in ARMS}, "Incomplete design")
    fingerprints, identities = defaultdict(list), defaultdict(list)
    panels_seen = {}
    trials, arms, pairs, counts, details = {}, {}, {}, {}, {}
    for case, (seed, budget, first) in DESIGN.items():
        panels = {}
        aligned = {}
        for arm in ARMS:
            tag = f"{case}-{arm}"
            manifest = sources[case, arm]
            filename = DATA / "scores" / (tag + ".json")
            require(sha(filename) == manifest["score_sha256"], f"{tag} score digest mismatch")
            score = load(filename)
            assert_fields(score, dict(track=case, commands=True, total=20,
                                      trace_sha256=manifest["trajectory_sha256"],
                                      starts=list(range(first, first + 20))), tag)
            require(len(score["rows"]) == 20, tag)
            panel = {}
            for i, x in enumerate(score["rows"]):
                start = first + i
                assert_fields(x, dict(start=start, order=i % 2), tag)
                require(re.fullmatch(r"[a-f0-9]{64}", x["initial_hash"]), "Invalid start hash")
                require(aligned.setdefault(start, x["initial_hash"]) == x["initial_hash"],
                        f"{tag} mismatched initial state {start}")
                panel[start] = trial(case, arm, seed, x)
                trials[case, arm, str(start)] = panel[start]
            require(len(set(aligned.values())) == len(panel), f"{tag} repeated initial state")
            panels[arm] = panel
            digest = score["trace_sha256"]
            require(panels_seen.setdefault(digest, score["rows"]) == score["rows"],
                    "Inconsistent scores for a shared trajectory digest")
            fingerprints[digest].append(tag)
            identities[manifest["policy_sha256"], digest].append(tag)
            details[tag] = arm_details(panel, score["rows"])
            ct = counts[tag] = summarize(list(panel.values()))
            assert_fields(score, dict(walking=ct["valid"], falls=ct["falls"], joint=ct["joint"],
                                      symptom_n=ct["target_events"], unscored=0,
                                      full=sum(t["full"] for t in panel.values())), tag)
            summary = dict(case=case, arm=arm, seed=seed, new_steps=budget, **ct)
            del summary["trials"]
            for metric in METRICS[case]:
                values = [v[metric] for v in panel.values() if v["gait"]]
                summary.update({metric + "_" + stat_name: fn(values) for stat_name, fn in STATS.items()})
            arms[case, arm] = summary
        pairs.update(contrasts(case, panels))
    compare_table("Trials.csv", ("case", "arm", "start"), trials)
    compare_table("Arms.csv", ("case", "arm"), arms)
    compare_table("Paired-changes.csv", ("case", "contrast", "order", "metric"), pairs)
    if reported is not None:
        for label, fields in details.items():
            actual = reported["arms"][label]
            for key, expected in fields.items():
                if key in actual:
                    compare_detail(actual[key], expected, label + "." + key)
        if "pairs" in reported:
            compare_detail(reported["pairs"], paired_details(trials, pairs), "pairs")
        if "identical_policy_and_trace" in reported:
            groups = reported["identical_policy_and_trace"]
            require(sorted(map(sorted, groups)) == sorted(map(sorted, identities.values())),
                    "Duplicate identities mismatch")
    totals = {name: sum(ct[name] for ct in counts.values()) for name in COUNTS}
    return dict(**totals, arms=counts, unique_trajectory_hashes=len(fingerprints),
                shared_trajectory_hashes=[labels for labels in fingerprints.values() if len(labels) > 1],
                paired_rows_checked=len(pairs), source_ledger_sha256=LEDGER_SHA256)


def check_report(reported, measured):
    assert_fields(reported, {f: measured[f] for f in COUNTS}, "Reported totals")
    require(reported["arms"].keys() == measured["arms"].keys(), "Mismatched conditions")
    for label, values in measured["arms"].items():
        assert_fields(reported["arms"][label], values, label)


def validate_artifacts(path):
    hashes = load(Path(path))
    require(isinstance(hashes, dict) and {"results.json", "handoff.json"} <= hashes.keys(),
            "Expected external handoff and results.json")
    require("verification.json" not in hashes, "Verification cannot be an input")
    for name, expected in hashes.items():
        p = (HERE / name).resolve()
        require(not Path(name).is_absolute() and p.is_relative_to(HERE) and sha(p) == expected,
                "External artifact failed its digest check")
    require(load(HERE / "handoff.json")["results_file"] == "results.json", "Unexpected results file")
    return hashes


def main():
    nonce = os.environ.get("AC_EXTERNAL_VERIFY_ID")
    inputs = os.environ.get("AC_EXTERNAL_INPUTS")
    external = nonce is not None or inputs is not None
    if external:
        require(nonce and inputs, "Missing runner nonce or input manifest")
        hashes = validate_artifacts(inputs)

    result = HERE / "results.json"
    reported = load(result) if external or result.exists() else None
    audit = recalculate(reported)
    checks = [
        "Archived score digests and source ledger match",
        "Starts, initial-state hashes and command orders match across all arms in each case",
        "Gait, target faults, joint successes and arm decisions agree with archived measurements",
        "Every archived trial, arm and paired continuous comparison agrees within CSV precision",
    ]
    if external or result.exists():
        check_report(reported, audit)
        checks.append("Recalculated counts and decisions agree with the separate primary analysis")
        extras = {"order_joint", "valid_means", "failure_reasons", "flags_on_valid"}
        if all(extras <= arm.keys() for arm in reported["arms"].values()):
            checks.append("Command-order outcomes, speed means, failures and descriptive flags agree")
        if "pairs" in reported:
            checks.append("All reported paired joint counts and matched metric differences agree")
        if "identical_policy_and_trace" in reported:
            checks.append("Identity groups agree with archived policy and trajectory digests")
    if external:
        require(validate_artifacts(inputs) == hashes, "Inputs changed during verification")
        write(HERE / "verification.json", dict(
            run_id=nonce, passed=True, input_sha256=hashes,
            checks=[dict(name=name, passed=True) for name in checks]))
    else:
        write(HERE / "audit.json", dict(**audit, checks=checks))
    print("Score-level audit passed.")
    print("  ".join(f"{key}={audit[key]}" for key in COUNTS))
    print(f"{len(audit['arms'])} arm summaries and {audit['paired_rows_checked']} paired comparisons.")
    print("Shared trajectory digests:", audit["shared_trajectory_hashes"])
    if not external and not result.exists():
        print("No separate results.json supplied. Checked archived reports only.")


if __name__ == "__main__":
    main()
