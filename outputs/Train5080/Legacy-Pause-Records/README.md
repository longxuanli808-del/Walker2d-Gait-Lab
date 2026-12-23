# Phase 4B and 4C pause records

These are the frozen exploratory jobs. Status fields preserve their values at suspension.
The archive contains the files on disk, including progress logs and recorded previews.
After process exit, unsaved RAM state cannot be recovered. Metrics and previews do not restore weights.
A checkpoint at step 0 contains only the initial policy. Exact continuation is not guaranteed.

| Run | Job | State steps | Latest logged steps | Last saved model and normalizer | Logged steps beyond save |
|---|---|---:|---:|---:|---:|
| p4b01 | impact0-8102 | 4,166,400 | 4,192,000 | 2,000,000 | 2,192,000 |
| p4b01 | impact1-8102 | 4,064,000 | 4,076,800 | 2,000,000 | 2,076,800 |
| p4c02 | impact0-7202 | 940,800 | 960,000 | 0 | 960,000 |
| p4c02 | impact1-7202 | 908,800 | 908,800 | 0 | 908,800 |
