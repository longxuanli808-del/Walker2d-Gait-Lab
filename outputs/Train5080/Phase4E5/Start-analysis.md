# First 800 ms | Foot separation

This exploratory check compares the maximum horizontal distance between the foot centers over the same first 100 control steps. All primary episodes are included in the trial data. A trace shorter than 800 ms has no estimate for that window. Duration and final height are from unmodified deterministic evaluations. An early ending can have multiple causes. Foot separation is descriptive only.

| Seed | KL stop | Outcome | Trials | With 800 ms | Median maximum in 800 ms (cm) | Median maximum across episode (cm) | Median terminal height (m) |
|---|---|---|---:|---:|---:|---:|---:|
| 47401 | off | Walk with target | 20 | 20 | 2.85 | 23.06 | 1.207 |
| 47401 | on | Walk without target | 2 | 2 | 11.80 | 22.63 | 1.140 |
| 47401 | on | Early termination | 18 | 18 | 0.20 | 0.34 | 0.791 |
| 48401 | off | Walk without target | 2 | 2 | 1.80 | 29.48 | 1.184 |
| 48401 | off | Early termination | 18 | 18 | 0.54 | 0.54 | 0.794 |
| 48401 | on | Early termination | 20 | 20 | 0.46 | 0.46 | 0.791 |

The last-100 training mean in the CSV includes episodes sampled during ongoing policy updates. It does not measure the final deterministic policy. Results are stratified by outcome after testing, with no new acceptance criteria.

[Trial values](Start-analysis.csv) · [Primary report](Phase4E5-Report.md)
