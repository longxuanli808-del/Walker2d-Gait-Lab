# Rapid | Held-out recurrence check

One fixed training seed per condition. The 20 shared starts are repeated trials. These estimates describe the selected case only.

U uses the unchanged reward. C uses current evidence. H adds narrative history. F structures the same history under headings.

| Arm | Blind ID | Full | Falls | Walks | Strict | Event / valid | Missing | Event-free walks | Tracking | Joint trials | Repair | Joint pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| U | 4c62f4289320ae665396d676 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |
| C | 92185fe1d9c391f5703a84c6 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |
| H | e10a7416c5286626e368e0bb | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |
| F | d33e16ad295af13537389e0e | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |

Counts use 20 trials per condition. The event rate uses valid walks only. Fewer than 16 walks or a missing target on a valid walk makes recurrence unassessable. Maintenance requires ≤10% and recurrence requires ≥30%. Intermediate rates are ambiguous. Invalid walks give no evidence of fault absence.

Tracking requires walking, speed MAE ≤0.15 m/s and response ≥0.15 m/s. Joint trials also require absence of the original fault. A joint pass requires a maintained repair and at least 16 joint trials.

* U is at the observed event floor. No further reduction is measurable.
* C is at the observed event floor. No further reduction is measurable.
* H is at the observed event floor. No further reduction is measurable.
* F is at the observed event floor. No further reduction is measurable.

## Matched differences

Counts show the first arm versus the second. Differences are first minus second in percentage points. Events use only pairs with two measured valid walks. Other outcomes keep all starts.

| Pair | Valid pairs | Events | Walking | Tracking | Joint trials | Joint pass difference |
|---|---:|---|---|---|---|---:|
| F-C | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | +0 |
| F-H | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | +0 |
| C-U | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | 0 vs 0 of 20 (+0.0 pp) | +0 |

A difference involving an unassessable arm is descriptive only. When the reference already maintains its repair, fewer events cannot improve its maintenance classification.

## Sensitivity to missing outcomes

The ranges below allow each invalid or unmeasured start to take either event label. They use all 20 starts and leave the conditional decision unchanged.

* F-C ranges from +0.0 to +0.0 percentage points.
* F-H ranges from +0.0 to +0.0 percentage points.
* C-U ranges from +0.0 to +0.0 percentage points.

## Other symptoms

Counts use measured valid walks. These symptoms do not affect the decision.

* U recorded persistent toe 0/20, excess flight 20/20, hard landing 0/20.
* C recorded persistent toe 0/20, excess flight 20/20, hard landing 0/20.
* H recorded persistent toe 0/20, excess flight 20/20, hard landing 0/20.
* F recorded persistent toe 0/20, excess flight 20/20, hard landing 0/20.

Anonymous score set SHA-256 `ebfcd84e4710b7ec0384338671a485519a1118fe58df1df04560c0b5c1577baa`.
