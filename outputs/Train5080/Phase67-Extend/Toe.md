# Toe | Held-out recurrence check

One fixed training seed per condition. The 20 shared starts are repeated trials. These estimates describe the selected case only.

U uses the unchanged reward. C uses current evidence. H adds narrative history. F structures the same history under headings.

| Arm | Blind ID | Full | Falls | Walks | Strict | Event / valid | Missing | Event-free walks | Tracking | Joint trials | Repair | Joint pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| U | 4eac2417aa1c01860f86b1f2 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |
| C | d5d81276aed31b8d1664cf88 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |
| H | f57d7e37cd8c91a0c24b9646 | 13 | 7 | 13 | 13 | 0/13 (0.0%) | 0 | 13 | 0 | 0 | unassessable | No |
| F | 1332f615962d92d1f75bad6e | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |

Counts use 20 trials per condition. The event rate uses valid walks only. Fewer than 16 walks or a missing target on a valid walk makes recurrence unassessable. Maintenance requires ≤10% and recurrence requires ≥30%. Intermediate rates are ambiguous. Invalid walks give no evidence of fault absence.

Tracking requires walking, speed MAE ≤0.15 m/s and response ≥0.15 m/s. Joint trials also require absence of the original fault. A joint pass requires a maintained repair and at least 16 joint trials.

* U is at the observed event floor. No further reduction is measurable.
* C is at the observed event floor. No further reduction is measurable.
* H is unassessable because of fewer than 16 valid walks.
* F is at the observed event floor. No further reduction is measurable.

## Matched differences

Counts show the first arm versus the second. Differences are first minus second in percentage points. Events use only pairs with two measured valid walks. Other outcomes keep all starts.

| Pair | Valid pairs | Events | Walking | Tracking | Joint trials | Joint pass difference |
|---|---:|---|---|---|---|---:|
| F-C | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | +0 |
| F-H | 13 | 0 vs 0 of 13 (+0.0 pp) | 20 vs 13 of 20 (+35.0 pp) | 0 vs 0 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | +0 |
| C-U | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | +0 |

A difference involving an unassessable arm is descriptive only. When the reference already maintains its repair, fewer events cannot improve its maintenance classification.

## Sensitivity to missing outcomes

The ranges below allow each invalid or unmeasured start to take either event label. They use all 20 starts and leave the conditional decision unchanged.

* F-C ranges from +0.0 to +0.0 percentage points.
* F-H ranges from -35.0 to +0.0 percentage points.
* C-U ranges from +0.0 to +0.0 percentage points.

## Other symptoms

Counts use measured valid walks. These symptoms do not affect the decision.

* U recorded fast short 20/20, excess flight 0/20, hard landing 0/20.
* C recorded fast short 20/20, excess flight 0/20, hard landing 0/20.
* H recorded fast short 13/13, excess flight 0/13, hard landing 0/13.
* F recorded fast short 20/20, excess flight 0/20, hard landing 0/20.

Anonymous score set SHA-256 `a2f02ea3a5ee7e31f5f4b4f8507baf0cbe778170821bcacddd337e544be12b6b`.
