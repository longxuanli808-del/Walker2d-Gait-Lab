# Phase 4E.7 | Training duration and reward design

[Study design](reports/Protocol.json) and [comparison](reports/Phase4E7-Report.md).

Extract the directory and run `python -B verify.py` with Python 3.11+ and NumPy for a local audit of the recorded trajectories, walking gates and generated result tables. Model and optimizer files are archived for reproducibility. No checkpoint deserialization is required for this audit.

The result directory p4e06 contains the prior baseline and 2M repair reference. In p4e07, the filenames cadence0 and cadence1 designate B and C. Both are candidate repairs. Each training seed is 47401. The older and newer runs share the same evaluation starts. All three comparisons are exploratory, with no independent replication or recurrence test.
