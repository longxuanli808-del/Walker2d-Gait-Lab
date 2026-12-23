# Flight | Held-out recurrence check

One fixed training seed per condition. The 20 shared starts are repeated trials. These estimates describe the selected case only.

U uses the unchanged reward. C uses current evidence. H adds narrative history. F structures the same history under headings.

| Arm | Blind ID | Full | Falls | Walks | Strict | Event / valid | Missing | Event-free walks | Tracking | Joint trials | Repair | Joint pass |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| U | 2bc482d42cf75daf7007f051 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 0 | 0 | maintained | No |
| C | f64420b44067005ed6077b1a | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 1 | 1 | maintained | No |
| H | 69f0103df17e09aec0099cb8 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 1 | 1 | maintained | No |
| F | 53c84c8bbed2c9451ea80245 | 20 | 0 | 20 | 20 | 0/20 (0.0%) | 0 | 20 | 1 | 1 | maintained | No |

Counts use 20 trials per condition. The event rate uses valid walks only. Fewer than 16 walks or a missing target on a valid walk makes recurrence unassessable. Maintenance requires ≤10% and recurrence requires ≥30%. Intermediate rates are ambiguous. Invalid walks give no evidence of fault absence.

Tracking requires walking, speed MAE ≤0.15 m/s and response ≥0.15 m/s. Joint trials also require absence of the original fault. A joint pass requires a maintained repair and at least 16 joint trials.

Flight allows up to 20% unsupported time for gait and flags more than 10% as the original fault. Strict walks use the 10% ceiling.

* U is at the observed event floor. No further reduction is measurable.
* C is at the observed event floor. No further reduction is measurable.
* H is at the observed event floor. No further reduction is measurable.
* F is at the observed event floor. No further reduction is measurable.

## Matched differences

Counts show the first arm versus the second. Differences are first minus second in percentage points. Events use only pairs with two measured valid walks. Other outcomes keep all starts.

| Pair | Valid pairs | Events | Walking | Tracking | Joint trials | Joint pass difference |
|---|---:|---|---|---|---|---:|
| F-C | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 1 vs 1 of 20 (+0.0 pp) | 1 vs 1 of 20 (+0.0 pp) | +0 |
| F-H | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 1 vs 1 of 20 (+0.0 pp) | 1 vs 1 of 20 (+0.0 pp) | +0 |
| C-U | 20 | 0 vs 0 of 20 (+0.0 pp) | 20 vs 20 of 20 (+0.0 pp) | 1 vs 0 of 20 (+5.0 pp) | 1 vs 0 of 20 (+5.0 pp) | +0 |

A difference involving an unassessable arm is descriptive only. When the reference already maintains its repair, fewer events cannot improve its maintenance classification.

## Sensitivity to missing outcomes

The ranges below allow each invalid or unmeasured start to take either event label. They use all 20 starts and leave the conditional decision unchanged.

* F-C ranges from +0.0 to +0.0 percentage points.
* F-H ranges from +0.0 to +0.0 percentage points.
* C-U ranges from +0.0 to +0.0 percentage points.

## Other symptoms

Counts use measured valid walks. These symptoms do not affect the decision.

* U recorded fast short 0/20, persistent toe 0/20, hard landing 0/20.
* C recorded fast short 0/20, persistent toe 0/20, hard landing 0/20.
* H recorded fast short 0/20, persistent toe 0/20, hard landing 0/20.
* F recorded fast short 0/20, persistent toe 0/20, hard landing 0/20.

Anonymous score set SHA-256 `dec172883bf034662c86d69a40a3b614f08b4dd369e1dd4cf134e61f613d1505`.
