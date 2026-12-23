# Phase 4E.11 | Walker2d heel lowering

Open report/Phase4E11-Report.md first. The primary comparison uses 20 fresh held-out starts (530000-530019) on the shared H source at +10M and the V3 policy at +18M. V3 uses staged heel rewards. H controls for continued training under the previous heel reward. Both branches use training seed 47401.

Step counts start from the shared C policy at 8M. Both branches reloaded the same Phase 4E.10 H policy, optimizer and normalization statistics and trained for another 8M steps. Both started new episodes and reset their random streams. Exact equivalence to uninterrupted training is untested.

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 or later and NumPy installed. This verifies the file inventory, checks optimizer history, recomputes scores from recorded trajectories and regenerates the report in rebuilt/. Each rebuilt table and the report must match the packaged copy. Verification uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

The report folder also includes Secondary-Gait-Measures.md and the results figure in PDF and PNG. The verifier rebuilds the tables and supplement. To plot the corresponding figure separately, install matplotlib and run python3 -B figure11.py rebuilt in this folder after verification.

The posture supplement tests whether the torso was low enough to permit a two-sample heel lowering event and separately measures startup contact.

## Contents

- archive/training/p4e11/study.json records the experimental design. The earlier detector rules file includes legacy study text. Only its inherited detector settings are used. The criteria line in study.json still names U and H from the previous study. Here the deployed arms are heel0 for H and heel1 for V3.
- archive/results/p4e11/diagnostics stores 240 trajectories in 12 sets, with starts and per-episode scores. Development starts (481000-481019) cover +10M, +12M, +14M, +16M and +18M. Three held-out sets have the -hold label and cover +10M and +18M. Within each split the +10M source is evaluated once using the heel0 tag.
- archive/checkpoints/p4e11 contains the same +10M source policy and normalizer for each branch, plus individual snapshots at +12M, +14M, +16M and +18M.
- archive/results/p4e11/heel0-47401 is H. The corresponding heel1-47401 directory is V3. Each includes preview clips, 1,253 metric rows (the restored state and 1,252 further iterations) and a final reload test.
- When available, analysis/ holds supplemental diagnosis and design notes. These are hashed and preserved separately from the reports rebuilt by verify.py.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
