# Phase 4E.9 | Walker2d heel lowering

Open report/Phase4E9-Report.md first. The primary comparison uses 20 new initial states (492000-492019) on the source and the +2M H policy. H rewards lowering the heel under load. U controls for continuing training at the same lower learning rate. The training seed is shared across arms. Files under archive/ preserve the original records.

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 and NumPy installed. This verifies the file inventory, recomputes scores from raw arrays, and regenerates the report in rebuilt/. It uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

## Contents

- archive/training/p4e09/study.json records the experimental design. The earlier detector rules file includes legacy study text. Only its inherited detector settings are used.
- archive/results/p4e09/diagnostics stores raw simulation trajectories, starts and per-episode scores. Files ending in -hold are the separate endpoint evaluations. The +0 source diagnostic is shared.
- archive/checkpoints/p4e09 contains two branches, each with a copy of the same +0 source policy and normalizer and four later snapshots. The original source is Phase 4E.7 C at 8M.
- archive/results/p4e09/heel0-47401 is U. The corresponding heel1-47401 directory is H. Each includes preview clips, 313 optimization iterations plus the initial state, and the final reload test.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
