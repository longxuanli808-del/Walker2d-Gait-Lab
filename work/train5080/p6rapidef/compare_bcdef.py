"""Compare five frozen Rapid policies on the original and reversed command orders."""
from collections import Counter
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "p6rapidd"))
from report import (HASHES, ORDERS, OUT, by_order, endpoint, flags, matched, panel,
                    passes, reasons, save, speed_table)

ROOT = OUT.parent
DEST = ROOT / "Phase6-Rapid-BCDEF"
SPECS = (("B", "AB", 1.25), ("C", "C", 1.50), ("D", "D", 1.50),
         ("E", "EF", 1.35), ("F", "EF", 1.40))


def collect(specs):
    data = {}
    baseline = None
    for key, source, slope in specs:
        label = f"Rapid-{key}"
        folder = ROOT / f"Phase6-Rapid-{source}" / label
        orig, _, check, state, cfg = endpoint(folder, slope)
        rev, _, _ = panel(ROOT / f"Phase6-Rapid-{key}-Order", label, "Swapped")
        cfg["adjustment"].pop("discount_slope")
        common = cfg, tuple(state[k] for k in HASHES)
        if baseline is None:
            baseline = common
        assert common == baseline, f"Training settings or initial state mismatch in {label}"
        both = orig + rev
        assert len(matched(data["B"]["rows"] if data else both, both)) == 40
        rev_index = {r["start"]: r for r in rev}
        assert set(rev_index) == set(check["starts"])
        for row in orig:
            other = rev_index[row["start"]]
            assert row["initial_hash"] == other["initial_hash"] and row["order"] != other["order"]
        orders = [by_order(both, order) for order in ORDERS]
        slow, fast = [{r["start"]: r["joint_pass"] for r in rows} for rows in orders]
        assert slow.keys() == fast.keys() and len(slow) == 20
        ct = Counter((slow[k], fast[k]) for k in slow)
        for row in both:
            row["passes_both_orders"] = slow[row["start"]] and fast[row["start"]]
            row["discount_slope"] = slope
            row["transition_bonus"] = key == "D"
        data[key] = dict(rows=both, orig=orig, swap=rev, paired=ct, orders=orders,
                         passed=check["passed"], slope=slope)
    return data


def table(labels, values):
    return ["| " + " | ".join(labels) + " |",
            "|---|" + "---:|" * (len(labels)-1),
            *["| " + " | ".join(map(str, row)) + " |" for row in values]]


def render(data):
    passed = [key for key, item in data.items() if item["passed"]]
    lead = (", ".join(passed) + " met all original criteria."
            if passed else "No policy met all original criteria.")
    all_rows, summary, orders, pairs, failures, panels, pooled = [], [], [], [], [], [], []
    for key, item in data.items():
        orig, rev, rows, ct = (item[k] for k in ("orig", "swap", "rows", "paired"))
        all_rows.extend(rows)
        valid = [r for r in orig if r["valid_walk"]]
        summary.append([key, f"{item['slope']:.2f}", passes(orig), len(valid),
                        flags(valid,"rapid_short_steps"), sum(r["rapid_short_steps"] is None for r in valid),
                        "Pass" if item["passed"] else "Hold"])
        pairs.append([key, passes(orig), passes(rev), *map(passes, item["orders"]),
                      passes(rows), ct[True,True], ct[True,False], ct[False,True], ct[False,False]])
        failures.append([key, reasons(orig), reasons(rev)])
        panels.append((key,orig))
        pooled.append((key,rows))
    for i,order in enumerate(ORDERS):
        orders.extend((f"{k} · {order}",item["orders"][i]) for k,item in data.items())
    lines = [
        "# Phase 6 · Rapid short steps · Five-policy comparison", "",
        "**" + lead + "** " +
        " ".join(f"{k} passed {passes(v['orig'])}/20." for k,v in data.items() if k in ("E","F")), "",
        "## Original panel", "",
        *table(["Policy","Slope","Passes /20","Walks /20","Rapid / walks","Unscored walks","Decision"],summary), "",
        "Each trial requires a valid walk without rapid short steps, speed MAE ≤ 0.15 m/s and a fast-minus-slow speed gap ≥ 0.15 m/s. The policy requires at least 16 passes, complete scoring and at most 10% rapid short steps among valid walks. Only the original panel determines this decision.", "",
        "## Reversing the command order", "",
        *table(["Policy","Original /20","Reversed /20","Slow first /20","Fast first /20","Total /40","Both /20","Slow only","Fast only","Neither"],pairs), "",
        "Each of 20 starts received both command orders. The last four columns count matched starts. The 40 trials include repeated measurements on the same starts.", "",
        "## Missed criteria", "",
        *table(["Policy","Original","Reversed"],failures), "",
        "Combined reasons count each failed trial once. High MAE indicates a speed error above 0.15 m/s. Low gap indicates a speed difference below 0.15 m/s.", "",
        "## Speed and gait", "",
        "All speeds and errors are means across valid walks in m/s. MAE is mean absolute error. Slow 1st s and Slow 2nd s split the slow command by second. Flight and Toe are descriptive only.", "",
        "### Original panel", "", *speed_table(panels), "",
        "### Both panels combined", "", *speed_table(pooled), "",
        "### By command order", "", *speed_table(orders), "",
        "## Controls and scope", "",
        "Each run began at the same 10M-step Rapid-V2 checkpoint and added 2M steps with training seed 710002. Starting policy, normalization, optimizer, first rollouts, reset IDs and initial-state hashes matched. All policies used a 50% discount cap and inference gain 1.25. Only D used a short fast-to-slow tracking bonus.", "",
        "Each 8 s schedule began and ended at 1.30 m/s. The middle blocks targeted 1.10 and 1.50 m/s in opposite orders. Order also changes when the slow block occurs. This fixed-seed comparison does not quantify variation across training runs.", "",
        f"[Outcomes by start](MatchedStarts.csv) · [All {len(all_rows)} trial records](Trials.csv) · [E and F protocol](../Phase6-Rapid-EF/Protocol.md)"
    ]
    return all_rows, lines


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    runs = collect(SPECS)
    records, report_lines = render(runs)
    assert len(records) == 200
    DEST.mkdir(exist_ok=True)
    outcomes = {(r['start'], r['order'], r['policy'][-1]): r['outcome'] for r in records}
    assert len(outcomes) == 200
    with (DEST/'MatchedStarts.csv').open('w', encoding='utf-8', newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(['Start', 'Order', 'Panel', *runs])
        for row in sorted(runs['B']['rows'], key=lambda r:(r['start'], r['panel'])):
            writer.writerow([row['start'],row['order'],row['panel'],
                             *(outcomes[row['start'],row['order'],k] for k in runs)])
    save(DEST, records, report_lines)
