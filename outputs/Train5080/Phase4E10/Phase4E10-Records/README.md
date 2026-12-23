# Phase 4E.10 | Walker2d heel lowering

Open report/Phase4E10-Report.md first. The primary comparison uses 20 fresh held-out starts (510000-510019) on the source and the +10M H policy. H rewards lowering the heel under load. U controls for continued training with the original reward. The +2M to +10M comparison within each branch measures change during this extension. Both branches share training seed 47401.

Added steps count from the Phase 4E.7 C policy at 8M. The two +2M checkpoints are the separate Phase 4E.9 endpoints. Each arm resumed its policy, optimizer and normalization statistics and trained for another 8M steps. Both started new episodes and reset their random streams. Exact equivalence to uninterrupted training is untested.

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 and NumPy installed. This verifies the file inventory, checks optimizer history, recomputes scores from recorded trajectories and regenerates the report in rebuilt/. Each rebuilt table and the report must match the packaged copy. Verification uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

The report folder also includes Secondary-Gait-Measures.md and the results figure in PDF and PNG. The verifier rebuilds the tables and supplement. To plot the corresponding figure separately, install matplotlib and run python3 -B figure10.py rebuilt in this folder after verification.

## Contents

- archive/training/p4e10/study.json records the experimental design. The earlier detector rules file includes legacy study text. Only its inherited detector settings are used.
- archive/results/p4e10/diagnostics stores 320 trajectories in 16 sets, with starts and per-episode scores. Development starts (481000-481019) cover +0, +2M, +4M, +6M, +8M and +10M. The five held-out sets have the -hold label and cover +0, +2M and +10M. The +0 source evaluation is shared within each split.
- archive/checkpoints/p4e10 contains each branch's own +2M policy and normalizer, plus snapshots at +4M, +6M, +8M and +10M. The shared +0 model is referenced by digest in study.json and is outside this archive.
- archive/results/p4e10/heel0-47401 is U. The corresponding heel1-47401 directory is H. Each includes preview clips, 1,253 metric rows (the restored state and 1,252 further iterations) and a final reload test.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
