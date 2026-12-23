# Walker2d | score-level reproduction

This package reconstructs the reported analysis from 12 archived score files and 240 assigned trial records. Run the following in this directory using Python 3.10 or later. The analysis uses only the standard library. It does not require network access, a GPU, the simulator or an AutoConference account.

```sh
python3 calculate.py
python3 verify.py
python3 crosscheck.py
```

On Windows use `py -3` in place of `python3`. Keep the data folder unchanged. The first script replaces results.json and the second writes audit.json. Each script exits with a nonzero status on inconsistency. To check the supplied results without replacing them, run the last two commands directly.

## What the scripts check

1. `calculate.py` builds the counts, joint gains and losses, speed means, continuous contrasts and identity groups. It reads Trials.csv first, then reads original scores for secondary warning flags and the ledger for identity.
2. `verify.py` independently recomputes outcomes from the per-arm score files, checks the source ledger and reconciles all 240 rows, 12 arm summaries and 126 continuous comparison rows. It checks the primary calculation when results.json is present.
3. `crosscheck.py` verifies the evidence manifest, nine prompt digests and returned edit pairs, experimental assignments, development evidence and the excluded flight example. It also checks both rates in Appendix B against the recorded timing data. It does not execute any archived training code.

## Expected results

The 240 records contain 214 valid walks, 9 falls and 17 other failures. There are 0 measured original events among valid walks and 154 joint successes. Joint counts in U, C, H, F order are 0/19/19/19 for rapid steps, 0/13/16/16 for toe support and 0/20/16/16 for flight. Toe-C has too few valid walks for an arm-level recurrence decision. There are eight distinct policy and trajectory digest pairs.

## Evidence map

- `data/throughput.csv` contains the two Walker2d-v5 rows for 128 environments from preliminary benchmark b03. Each run used the default reward, 8 physics workers on CPU, 6,400 warmup steps and 128,000 timed steps. The device column refers to policy inference and optimization. The rates include simulation, sampling and updates. These two runs are separate from the 12 adaptation runs and 240 trial records.
- `data/scores/` contains the original score files under case and condition labels. `data/Sources.csv` maps those labels to archived folders and checksums. The named folders refer to the original experiment archive.
- `data/Trials.csv`, `Arms.csv` and `Paired-changes.csv` are frozen exports. Blank event cells indicate unscored attempts. A percentage difference is in percentage points.
- `data/development-replication.csv` documents a separate replication attempt. `evidence/development.csv` describes the earlier selection pool. Neither contributes trials to the final evaluation.
- `evidence/` contains reward editor records, training and measurement source snapshots, confirmation hashes and a guide to the archived methods. Only the scripts in this top directory are needed to reproduce the score analysis.
- `experiment-plan.md` describes a retrospective check. `research-notes.md` describes its scope and findings.

The analysis does not reproduce training or rescore raw motion. The original checkpoint binaries, simulator traces and complete development archive are outside this package. Saved policy and trajectory digests document identity claims. Only the score files and other bundled evidence can be verified directly. No new platform writing history is implied.
