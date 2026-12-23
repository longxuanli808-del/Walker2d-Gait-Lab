# Walker2d | Three exploratory pilots

Each R0 is evaluated on 20 new starts. A case proceeds to R1 only at 16 or more walking trials and a target rate of at least 30% among those walks. R1 training starts from scratch with the same seed, starting weights and 2M environment steps. Each fit uses CPU PPO, 128 environments and no KL stopping. A dash indicates that an event rate or paired comparison is undefined.

| Case | Seed | Arm | Source | Full | Walks | Strict | Target / walks | Median time (s) |
|---|---:|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | 47401 | R0 | p4e05 | 20/20 | 20/20 | 20/20 | 20/20 | 8.000 |
| Rapid short steps | 47401 | R1 | New fit | 16/20 | 16/20 | 16/20 | 16/16 | 8.000 |
| Landing impact | 27401 | R0 | New fit | 11/20 | 11/20 | 11/20 | 0/11 | 8.000 |
| Excess flight | 37401 | R0 | p4e03 | 19/20 | 19/20 | 0/20 | 19/19 | 8.000 |
| Excess flight | 37401 | R1 | New fit | 0/20 | 0/20 | 0/20 | — | 1.680 |

The flight screen follows Phase 4D. Walking tests in this case allow up to 20% unsupported time so that the target above 10% can be observed. Strict walks use the 10% ceiling for every case. The other ten checks apply in both versions.

The two frozen baselines were selected after examining earlier trials. All primary resets here are new. The cadence R1 reward and the flight R0 reward share the same formulation. Cases use different seeds. They do not establish three independent replications.

Rapid short steps require both more than 5 steps/s and a median lead under 30 cm. A pilot pass also requires at least 0.5 fewer steps/s, at least 5 cm more lead and no new hard landings on matched starts. A hard landing requires a load statistic above 4 BW. The impact baseline encourages swing clearance and does not directly reward impact force.

## Matched comparison

Both policies must walk from the same initial state at speeds within 0.20 m/s. The pilot requires at least 10 matches, a baseline event rate of at least 30% and a repaired rate of at most 10%. Each arm needs at least 16 walking passes. R1 must also reach 16 strict walking passes. A failed walk has no event label. Unassessable effects provide no evidence of repair.

| Case | Matched | R0 target | R1 target | Result |
|---|---:|---:|---:|---|
| Rapid short steps | 16 | 16/16 | 16/16 | repair missed |
| Landing impact | — | — | — | R0 missed |
| Excess flight | 0 | — | — | repair missed |

## Measurements on walking trials

Each value is the mean of the indicated measure across walking trials for that arm. Leads describe median separation at accepted touchdowns. Load is the lower empirical 90th percentile of per-strike peaks in body weights (BW). The two arms can have different sets of walking trials. Use the matched rows for effects.

| Case | Arm | Speed (m/s) | Cadence (Hz) | Lead (cm) | Load (BW) | Unsupported |
|---|---|---:|---:|---:|---:|---:|
| Rapid short steps | R0 | 1.420 | 5.313 | 17.440 | 2.418 | 0.486% |
| Rapid short steps | R1 | 1.308 | 5.198 | 15.811 | 2.542 | 1.523% |
| Landing impact | R0 | 1.350 | 3.093 | 36.415 | 3.117 | 4.683% |
| Excess flight | R0 | 1.300 | 3.275 | 31.829 | 2.854 | 11.683% |
| Excess flight | R1 | — | — | — | — | — |

## Decision scope

These are development screens. Seed replication and independent motion review are pending. No case is promoted to Phase 5 by this run.

[Design](Protocol.json) · [Trials](Phase4E6-Episodes.csv) · [Paired gates](Phase4E6-Pairs.csv) · [Walking checks](Phase4E6-Checks.csv) · [Training](Phase4E6-Compute.csv)
