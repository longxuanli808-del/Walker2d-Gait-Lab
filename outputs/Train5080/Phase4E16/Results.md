# Walker2d replication · Phase 4E.16

**One of nine planned comparisons passed the numerical screen.** Six missed at least one criterion and two lacked an eligible source policy. None of the three cases passed on all three training seeds. Anonymous gait review remains pending. This experiment evaluates repair at the final checkpoint. It does not test whether a repaired behavior later recurs.

The queue ran on 16 December 2026 from 17:50:56 to 19:57:51 UTC. It finished 20 jobs in 2 h 6 min 55 s. The eligibility rule skipped four 8M-step toe jobs, leaving 166M completed steps out of a maximum of 198M. No jobs failed technically.

## Results by training seed

Each policy was tested on the same 20 held-out starts. Walk counts show control → repair, each out of 20. Matched walks share a starting state and differ in speed by at most 0.20 m/s. An em dash means that the downstream comparison was skipped.

| Case | Seed | Valid walks | Matched | Screen | Observation |
|---|---|---:|---:|---|---|
| Rapid short steps | 610001 | 20 → 20 | 20 | Missed | No rapid short steps in the control. |
| Rapid short steps | 610002 | 14 → 17 | 11 | Missed | No control events. Control walking also fell below 16/20. |
| Rapid short steps | 610003 | 19 → 0 | 0 | Missed | No control events. No valid repair walks. |
| Persistent toe support | 610001 | — | — | Ineligible | The V3 source walked on 20/20 starts with no toe events. |
| Persistent toe support | 610002 | 20 → 17 | 17 | Missed | Toe support persisted on all 17 matched walks in both arms. |
| Persistent toe support | 610003 | — | — | Ineligible | The V3 source had no valid walks. |
| Unsupported time | 610001 | 19 → 0 | 0 | Missed | No valid repair walks. A paired effect cannot be estimated. |
| Unsupported time | 610002 | 18 → 18 | 16 | **Passed** | Mean unsupported time fell from 7.67% to 0.58% across matched walks. |
| Unsupported time | 610003 | 17 → 19 | 17 | Missed | Mean unsupported time fell from 3.262% to 0.0084%. Only the absolute reduction criterion failed. |

## Interpretation

The control policies did not reproduce rapid short steps in any valid walk across the three seeds. This limits what the experiment can establish about that repair. The toe intervention could be evaluated on only one seed. Its matched mean heel height changed from 5.166 to 5.157 cm, and the toe event count stayed at 17/17.

Unsupported time decreased in every matched walk for seeds 610002 and 610003. The prespecified minimum reductions were 5 percentage points and 50% relative. Seed 610002 cleared both with 7.09 percentage points and 92.46%. Seed 610003 achieved 3.25 percentage points and 99.74%. Its control mean was already below 5%, making the absolute criterion unreachable even at zero unsupported time. The result retains its original classification. The matched walks within each seed do not constitute independent training replications.

## Verification

The first ten serial and concurrent updates matched in the designated probe. All 20 final model and normalization file pairs matched the recorded hashes. Recomputing the screens from the saved evaluation rows reproduced all nine classifications. The [protocol](Protocol.md) and [per-seed data](Paired-results.csv) provide the criteria and individual measurements. Blank cells indicate unavailable or inapplicable measurements. The flight event counts in the CSV use the historical 10% flag. The primary flight endpoint is mean unsupported time.
