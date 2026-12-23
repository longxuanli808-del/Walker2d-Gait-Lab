# Matched checkpoint review

**Both staged Phase 5 policies met the threshold at 10M additional steps.** The matched continuous Phase 6 policies missed it. Each comparison reused the same 20 development starts, including ten slow-first and ten fast-first schedules. Each direction has a single training seed. The staged training schedule changes simulator starts and resets random streams, so the difference cannot identify one cause.

| Case | Schedule | New steps | Input gain | Walk /20 | Joint /20 | Faults / walks | MAE (m/s) | Gap (m/s) | Ends before 2 s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rapid | Staged | 10M | 1.25× | 20 | 17 | 0/20 | 0.0916 | 0.1621 | 0 |
| Rapid | Staged | 10M | 1× | 20 | 4 | 0/20 | 0.0949 | 0.1434 | 0 |
| Rapid | Staged | 12M | 1.25× | 19 | 18 | 0/19 | 0.0971 | 0.1982 | 0 |
| Rapid | Staged | 12M | 1× | 19 | 11 | 0/19 | 0.1033 | 0.1493 | 0 |
| Rapid | Continuous | 2M | 1.25× | 19 | 0 | 0/19 | 0.1230 | 0.0230 | 0 |
| Rapid | Continuous | 4M | 1.25× | 20 | 0 | 0/20 | 0.1244 | 0.0551 | 0 |
| Rapid | Continuous | 6M | 1.25× | 20 | 0 | 0/20 | 0.1176 | 0.1186 | 0 |
| Rapid | Continuous | 8M | 1.25× | 20 | 0 | 0/20 | 0.1117 | 0.0921 | 0 |
| Rapid | Continuous | 10M | 1.25× | 20 | 0 | 0/20 | 0.1159 | 0.0852 | 0 |
| Rapid | Continuous | 10M | 1× | 20 | 0 | 0/20 | 0.1219 | 0.0661 | 0 |
| Toe | Staged | 10M | 2× | 20 | 20 | 0/20 | 0.0789 | 0.1692 | 0 |
| Toe | Staged | 10M | 1× | 20 | 0 | 0/20 | 0.0985 | 0.0961 | 0 |
| Toe | Staged | 12M | 2× | 20 | 20 | 0/20 | 0.0713 | 0.2107 | 0 |
| Toe | Staged | 12M | 1× | 20 | 0 | 0/20 | 0.0982 | 0.1101 | 0 |
| Toe | Continuous | 2M | 2× | 20 | 0 | 0/20 | 0.0952 | 0.1165 | 0 |
| Toe | Continuous | 4M | 2× | 20 | 0 | 0/20 | 0.0952 | 0.1148 | 0 |
| Toe | Continuous | 6M | 2× | 20 | 0 | 0/20 | 0.1093 | 0.0727 | 0 |
| Toe | Continuous | 8M | 2× | 20 | 0 | 0/20 | 0.0957 | 0.1162 | 0 |
| Toe | Continuous | 10M | 2× | 15 | 0 | 0/15 | 0.1027 | 0.1220 | 5 |
| Toe | Continuous | 10M | 1× | 15 | 0 | 0/15 | 0.1181 | 0.0701 | 5 |

Rapid uses a gain of 1.25 and Toe uses 2. Unit gain is a diagnostic. At 10M, the staged Rapid score changed from 4 to 17 joint passes when the input gain changed. The staged Toe score changed from 0 to 20. The commanded speeds and thresholds stayed fixed.

Joint success requires valid walking without the original fault, MAE at most 0.15 m/s and speed gap at least 0.15 m/s in the same trial. A pass requires 16 joint successes and complete fault measurements on at least 16 valid walks with a fault rate of at most 10%. Mean values use valid walks only. The first command change occurs at 2 seconds.

The [trial table](Trials.csv) combines 320 newly scored trials with 80 prior 10M evaluations on the same development starts. No new training or formal history tests are counted in this review.
