# Walker2d training time

Local audit for *Do Reward Fixes Survive Task Adaptation?* The submitted paper is unchanged.

## Suggested addition to the compute statement

The 12 CPU-based PPO adaptation runs used 128 million additional environment steps. The runs took 4 h 40 min in aggregate. With up to three concurrent runs, the workstation spent 1 h 56 min on these fits. The intervals include final checkpoint verification and exclude subsequent scoring, prior repair training, development runs and idle gaps.

## Training intervals for the reported comparison

| Four runs per case | New steps | Sum of run times | Active time |
|---|---:|---:|---:|
| Rapid short steps | 48,000,000 | 1:41:53 | 1:10:11 |
| Persistent toe support | 40,000,000 | 1:28:59 | 1:09:35 |
| Excessive flight | 40,000,000 | 1:29:12 | 0:45:13 |
| All 12 | 128,000,000 | 4:40:04 | 1:55:38 |

Times use hours, minutes and seconds. Active time is the union of UTC intervals, so concurrent runs count once. It cannot be added across overlapping rows. The sum of run times counts each fit separately. Neither column measures CPU core-hours or time spent by the writing agent.

Each interval starts at the configuration timestamp and ends at the verified checkpoint. For the four flight fits the local archive retained only the end times and configuration digests. Reconstructing the configuration for each possible start second in the preceding hour produced one matching SHA-256 digest per run. The eight other fits have direct timestamps. All 12 records match the archived policy, trajectory and score identifiers in Phase7-Continuous/Sources.csv.

## Broader project estimate

The retained research runs span 1,438,080,000 environment steps. Including three estimated durations gives approximately **20 h 29 min of active workstation time** and **49 h 41 min summed across runs**. Some development records include setup and endpoint evaluation. The estimate includes unsuccessful runs and partial training, with hardware benchmarks, separate evaluations, drafting and idle time excluded.

| Records with timing evidence | New steps | Sum of run times | Active time |
|---|---:|---:|---:|
| Phases 2–4 | 1,000,080,000 | 33:36:38 | 13:58:57 |
| Phases 5–7 development, timed subset | 280,000,000 | 10:17:31 | 4:35:22 |
| Reported comparison | 128,000,000 | 4:40:04 | 1:55:38 |
| All timed intervals | 1,408,080,000 | 48:34:13 | 20:06:48 |

Three concurrent Phase6-Speed pilots of 10 million steps each started together. The local archive lacks their completion times. For the project estimate only, each receives the median of 13 other 10-million-step runs with training endpoints in Phases 6–7 (1,336 s, observed range 1,143–1,357 s). The raw ledger leaves these three end times blank. The reported comparison requires no imputed durations.

The Phase6-Check launcher verified completion of all three pilots before recording its start. This limits their combined contribution to active time to at most 35 min 55 s. Holding other intervals fixed, the archived project therefore spans between 20:06:48 and 20:42:43 of active time. This is a timing bound for the retained jobs only.

Both time columns use the same start and end timestamps. Some early runs include worker overhead beyond the internal timers in history.csv. Four partial runs stop at the last recorded update. One 717.18 s gap around a pause in Phase 4E.13 is excluded, including the time for one update. Restored steps and reused controls count only once.

## Local verification

From the project root, run the following commands against the existing local archives. These scripts read the experiment records and only regenerate audit files.

```sh
cd work/phase9/time-audit
python3 -B history.py && python3 -B pilot.py && python3 -B final.py && python3 -B summary.py
```

The underlying ledgers are [history.csv](../../work/phase9/time-audit/history.csv), [pilot.csv](../../work/phase9/time-audit/pilot.csv) and [final.csv](../../work/phase9/time-audit/final.csv).
