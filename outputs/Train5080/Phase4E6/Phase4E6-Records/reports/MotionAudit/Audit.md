# Phase 4E.6 | Walking and contact audit

These secondary checks leave recorded labels unchanged. Counts use 20 evaluation starts per policy. Only a walking pass can receive an event label. An empty event field or a dash indicates that the behavior was unassessable.

The flight screen allows up to 20% unsupported time to test for an event above 10%. The strict companion uses a 10% ceiling for every case. Both share all other walking criteria. A flight event and a strict walking pass are mutually exclusive by construction. Unsupported time measures foot load and does not directly measure foot height.

| Fit | Role | Complete | Walks | Target / walks | Unscored | Strict walks | Drag changes | Walk changes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| s47401-cadence0-2M | R0 | 20 | 20 | 20/20 | 0 | 20 | 0 | 0 |
| s47401-cadence1-2M | R1 | 16 | 16 | 16/16 | 4 | 16 | 0 | 0 |
| s27401-impact0-2M | R0 | 11 | 11 | 0/11 | 9 | 11 | 0 | 0 |
| s37401-flight0-2M | R0 | 19 | 19 | 19/19 | 1 | 0 | 0 | 0 |
| s37401-flight1-2M | R1 | 0 | 0 | — | 20 | 0 | 0 | 0 |

The drag calculation was repeated with the actual hip location, torso x minus 0.20 m times the sine of torso pitch. The final columns count changes in drag and overall walking labels across complete trials. Any discrepancy requires review. A disagreement cannot upgrade a failed trial.

## Median measures among walking passes

The last seven seconds of complete trials are scored. Lead measures the forward distance between foot centers at verified touchdown. Successive distance measures movement between alternating landing centers in world coordinates. Motion integrates absolute tangential contact speed while foot load is at least 5% of body weight, over the first 20 ms or the full stance. Landing load uses the registered within-trial 90th percentile in body weights.

| Fit | Steps/s | Lead (cm) | Successive (cm) | Motion 20 ms (cm) | Motion stance (cm) | Landing (BW) | Unsupported (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| s47401-cadence0-2M | 5.31 | 17.43 | 26.92 | 3.65 | 5.30 | 2.42 | 0.37 |
| s47401-cadence1-2M | 5.20 | 15.81 | 25.06 | 2.50 | 3.17 | 2.52 | 1.53 |
| s27401-impact0-2M | 3.09 | 36.41 | 43.87 | 2.19 | 3.35 | 3.13 | 4.74 |
| s37401-flight0-2M | 3.28 | 31.81 | 38.93 | 2.55 | 3.72 | 2.89 | 11.71 |
| s37401-flight1-2M | — | — | — | — | — | — | — |

[Per-trial data](Audit.csv) · [Contact timing](Intervals.md)
