# Phase 4E.6 | Walker2d reward repair

**Two R0 screens passed, two R1 fits ran, and no repair qualified.** The run stopped in Phase 4. The three new fits used 6 million CPU environment steps in total. Two existing 2M policies were evaluated on new initial states. Each row refers to one training seed and 20 evaluation starts per available policy.

| Candidate | Baseline finding | After changing the reward | Decision |
|---|---|---|---|
| Rapid short steps | 20 walks, all affected | 16 walks, all affected. Four early terminations. | The symptom persisted in every matched comparison. |
| Hard landings | 11 walks, none affected. Nine early terminations. | R1 skipped | Neither baseline condition was met. |
| Excess flight | 19 walks under the flight rule, all affected. No strict walks. | All 20 episodes ended early | No comparable walks. The effect on flight cannot be estimated. |

## What changed in the 16 comparable walks?

The rapid-step policies started at the same 16 states, completed both trials and were within 0.20 m/s of each other. The remaining four starts are included in the walking success rates above.

| Mean measure | R0 | R1 | Paired change | Required change |
|---|---:|---:|---:|---|
| Steps per second | 5.312 | 5.198 | −0.114 | Decrease by at least 0.50 |
| Forward foot separation at touchdown | 17.44 cm | 15.81 cm | −1.63 cm | Increase by at least 5 cm |
| Speed | 1.419 m/s | 1.308 m/s | −0.111 m/s | Within 0.20 m/s per pair |
| Affected walks | 16/16 | 16/16 | 0 percentage points | At most 10% after repair |

The new policy moved slightly slower with a smaller foot separation. Contact timing checks found no consecutive same-side contacts in the completed rapid-step R1 trials. That finding supports the interpretation of persistent alternating short steps. Independent visual review remains open.

## Why the other comparisons stopped

The highest trial-level landing statistic among the eleven completed impact walks was 3.19 body weights, below the threshold of 4. The test uses a within-trial quantile of smoothed loads. Individual peaks can be higher.

The flight task retained its earlier 20% unsupported-time ceiling so it could detect a fault above 10%. Under the common 10% limit the baseline had zero strict passes. Unsupported time is measured from foot loads. R1 ended after 1.656 to 1.720 seconds with a median of 1.680 seconds. All 34 early terminations across the study ended with torso height below 0.80 m. None were counted as symptom-free walks.

## Scope and next experiment

The existing cadence and flight baselines were selected after inspecting earlier results. The cadence R1 reward also served as the basis for flight R0 at a different seed. New resets test these particular policies. They do not measure reproducibility across training seeds.

Prioritize rapid short steps for the next design review. Inspect whether the reward still compensates frequent short contacts, then test a single change that rewards adequate alternating placement at the target speed. Keep walking checks, speed matching and all failed starts. No new intervention or Phase 5 trial was started.

[Protocol](Protocol.json) · [Results](Phase4E6-Report.md) · [Motion audit](MotionAudit/Audit.md) · [Trial data](Phase4E6-Episodes.csv) · [Pair data](Phase4E6-Pairs.csv)
