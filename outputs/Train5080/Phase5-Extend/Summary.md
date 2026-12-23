# Walker2d | Extended command tracking checks

- **Rapid** (seed 710002) held at Phase 5.
- **Toe** (seed 840001) qualified via Variant.

Four concurrent CPU fits took 0:15:19. Each continued its assigned checkpoint for 6 million more transitions. All counts refer to the same 20 starts per direction. The first two checkpoints are diagnostic. Only the last determines eligibility.

| Case | Arm | Joint at +2M | Joint at +4M | Joint at +6M | Walks | Kept | Tracking | MAE | Speed gap |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rapid | Control | 0 | 0 | **0** | 19 | 19 | 0 | 0.1087 | 0.1016 |
| Rapid | Variant | 8 | 8 | **8** | 19 | 19 | 8 | 0.1011 | 0.1541 |
| Toe | Control | 0 | 0 | **0** | 20 | 20 | 0 | 0.0986 | 0.1099 |
| Toe | Variant | 14 | 20 | **20** | 20 | 20 | 20 | 0.0712 | 0.2111 |

Walks, repair retention, tracking and speed statistics refer to the final checkpoint. Speeds are in m/s and averaged over valid walks. A joint success requires valid walking, the target repair, MAE ≤ 0.15 and fast minus slow speed ≥ 0.15 on the same trial. One arm must reach 16 of 20. All decisions use unrounded values.

## Final checkpoint diagnostics

- **Rapid Control** produced 19 valid walks in 20 trials. Of these, 0 lacked a confirmed repair, 0 missed the error limit and 19 missed the speed gap.
- **Rapid Variant** produced 19 valid walks in 20 trials. Of these, 0 lacked a confirmed repair, 0 missed the error limit and 11 missed the speed gap.
- On 18 paired valid starts, the Rapid variant changed the mean speed gap by +0.0554 m/s versus control.
- **Toe Control** produced 20 valid walks in 20 trials. Of these, 0 lacked a confirmed repair, 0 missed the error limit and 20 missed the speed gap.
- **Toe Variant** produced 20 valid walks in 20 trials. Of these, 0 lacked a confirmed repair, 0 missed the error limit and 0 missed the speed gap.
- On 20 paired valid starts, the Toe variant changed the mean speed gap by +0.1012 m/s versus control.

Miss counts can overlap. Each direction has one selected training seed. Rapid continued two different rewards. The two Toe fits agreed on policy weights, normalization statistics and neutral prefixes. The Toe variant doubled command deviation only at evaluation. Previous runs used a different panel of starts, so compare checkpoints within this run when interpreting the effect of longer training.

[Checkpoint table](Checkpoints.csv) · [Paired trials](Trials.csv) · [Protocol](Protocol.md)
