# Walker2d · Speed adaptation from completed repairs

Three paired cases, six fits, 12 million new transitions. The pilot ran for 0:09:22 including evaluation.

The three repaired policies passed the zero-update check with the new command input. We evaluated each pair on the same 20 new starts. The trials describe one training seed per case.

| Case | Fit | Full 8 s | Walk | Keep | Speed error | Fast − slow | Track | Joint | Fit check |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Rapid 710002 | Preserve | 20 | 20 | 20 | 0.1290 | 0.0017 | 0 | 0 | Pass |
| Rapid 710002 | Respond | 19 | 19 | 19 | 0.1251 | 0.0173 | 0 | 0 | Fail |
| Toe 840001 | Preserve | 20 | 20 | 20 | 0.1238 | -0.0023 | 0 | 0 | Pass |
| Toe 840001 | Respond | 20 | 20 | 20 | 0.1109 | 0.0570 | 0 | 0 | Fail |
| Flight 830002 | Preserve | 20 | 20 | 20 | 0.1269 | 0.0034 | 0 | 0 | Pass |
| Flight 830002 | Respond | 20 | 20 | 20 | 0.1068 | 0.0769 | 0 | 0 | Fail |

Each count uses 20 starts. Keep counts valid walks free of the target behavior. Speed error and fast minus slow are mean values in m/s among valid walks. Track requires a valid walk and both speed criteria. Joint also requires retention of the original repair.

## What limited each fit

| Case | Fit | Early end | Completed but invalid gait | Target / valid | Error ≤ 0.15 | Response ≥ 0.15 |
|---|---|---:|---:|---:|---:|---:|
| Rapid | Preserve | 0 | 0 | 0/20 | 20 | 0 |
| Rapid | Respond | 1 | 0 | 0/19 | 19 | 0 |
| Toe | Preserve | 0 | 0 | 0/20 | 20 | 0 |
| Toe | Respond | 0 | 0 | 0/20 | 20 | 0 |
| Flight | Preserve | 0 | 0 | 0/20 | 20 | 0 |
| Flight | Respond | 0 | 0 | 0/20 | 20 | 0 |

Preserve requires ≥16 walks, complete target measurements and ≤10% target events among valid walks. Respond requires ≥16 joint successes. Speed counts in the second table use valid walks. Failed walks cannot establish fault absence.

## Eligibility for the comparison

- **Rapid** · Held after failed checks for respond
- **Toe** · Held after failed checks for respond
- **Flight** · Held after failed checks for respond

The pilot evaluates command learning under a specified reward. It does not measure the benefit of repair histories.

[Training plan](Protocol.md) · [Individual trials](Trials.csv) · [Raw decisions](results.json) · [Downstream design](../Phase67-Adapt/Protocol.md)
