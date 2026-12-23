# Walker2d · Fixed cases for the Phase 5 pilot

These selected examples each represent a single training seed. The recorded outcomes describe the original 17-input policies at fixed target speed. A command-conditioned policy needs a separate evaluation. The histories contain no speed-tracking outcomes.

| Case | Training seed | Reset block begins | Control → repair | Original target on 20 matches | History |
|---|---:|---:|---|---|---|
| Rapid short steps | 710002 | 711001 | 4E.17 R0 → 4E.19 R3 | 20 → 0 affected walks | [Chronological](Rapid-H.txt) · [Structured](Rapid-F.md) |
| Persistent toe support | 840001 | 840001 | 4E.20 T0 → 4E.21 T1 | 20 → 0 affected walks | [Chronological](Toe-H.txt) · [Structured](Toe-F.md) |
| Excessive unsupported time | 830002 | 831001 | 4E.19 F0 → 4E.20 F1 | 18.35% → 0.31% mean time | [Chronological](Flight-H.txt) · [Structured](Flight-F.md) |

All six models met the walking screen on 20 of 20 starts. The two arms of each case share initialization and matched evaluation starts. Rapid continues the 8M checkpoint from seed 47401 for 4M steps at 0.000075. Toe and Flight use 8M steps from scratch at 0.0003, with a reload at 2M. Flight uses the ramped version of F1. The earlier fixed penalty for the same seed is a different model.

## Interpretation for the coordinator

The cases were selected after examining outcomes. The pilot concerns only these three examples. Each target was judged separately. A secondary behavior already present after repair must be distinguished from a subsequent recurrence of the original target.

## Reproduction

[Checkpoint references](checkpoints.json) list paths relative to .. Append .zip for model files and .pkl for observation normalizers. [Provenance](Provenance.json) records the historical source paths, reward code digests, training parameters and identical sentences used in both history formats. Exclude this coordinator note and the provenance metadata from editor prompts. [File hashes](SHA256.json) cover the bundle.

The offline verifier checks pinned archives, local reward files, checkpoint references, initial weights, rollout digests, recorded per-start outcomes, matching and history parity. Binary checkpoints and raw trajectory arrays reside on the training host. Independent visual review remains separate.

```sh
python3 -B work/train5080/p5fixed/records/bundle.py
```
