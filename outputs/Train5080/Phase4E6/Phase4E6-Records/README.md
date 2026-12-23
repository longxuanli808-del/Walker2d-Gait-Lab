# Phase 4E.6 | Walker2d reward repair

Start with [Findings](reports/Findings.md) and the [study design](reports/Protocol.json).
The archive holds training code, configuration, checkpoints, normalization statistics, metrics, episode arrays, and the evaluation scripts. Two R0 models were reused. Only relevant source files and configuration from the original runs are included.

Extract into a new directory and run `python -B verify.py` with Python 3.11+ and NumPy from its root. The script checks member hashes, runs synthetic tests, scores raw trajectories again, and compares generated reports with the archived originals. It does not train or use the network. Numeric formatting can vary across NumPy versions. The Windows package lock describes the original training environment. It is not required to audit these results.

The two randomized review pages are stored separately. No human ratings have been assigned.
