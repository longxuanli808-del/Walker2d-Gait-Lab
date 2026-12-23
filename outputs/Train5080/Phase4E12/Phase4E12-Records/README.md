# Phase 4E.12 | Walker2d heel lowering

Open report/Phase4E12-Report.md first. This is exploratory recovery from a previously unstable model. The V3 source at +18M passed 13/20 development starts before the new training, below the qualifying minimum of 16. No thresholds were relaxed. Each branch continued from the same saved V3 network, optimizer and normalization statistics from Phase 4E.11. Both reset episodes and random streams to matched seeds. Exact equivalence to uninterrupted training is untested.

H reuses the H reward on the V3 policy. V4 combines changes to startup stability and weight-bearing posture. The study does not include a continued unchanged V3 arm or isolate either change. Training used one seed (47401). Step counts are relative to C at 8M. Both arms continued for another 8M after +18M. Both arms and the shared snapshot were evaluated at 20 fresh starts (540000 to 540019).

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 or later and NumPy installed. This verifies the file inventory, checks optimizer history, recomputes scores from recorded trajectories and regenerates the report in rebuilt/. Each rebuilt table and the report must match the packaged copy. Verification uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

The report folder also includes Secondary-Gait-Measures.md and the results figure in PDF and PNG. The verifier rebuilds the tables and supplement. To plot the corresponding figure separately, install matplotlib and run python3 -B figure12.py rebuilt in this folder after verification.

The posture supplement tests whether the torso was low enough to permit a two-sample heel lowering event and separately measures startup contact.

## Contents

- archive/training/p4e12/study.json records the experimental design. The earlier detector rules file is for inherited detector settings.
- archive/results/p4e12/diagnostics contains 240 trajectories and their scores. There are nine development sets covering five saved steps and three held-out sets (the shared snapshot and the two endpoints).
- archive/checkpoints/p4e12 contains the shared V3 policy and normalizer at +18M and snapshots at +20M, +22M, +24M and +26M.
- archive/results/p4e12/heel0-47401 is H. The heel1-47401 directory is V4. Both include 84 preview clips starting at 483000, 1,253 metric rows (the restored state and 1,252 further iterations) and a final reload test. The previews illustrate the training trajectory. They are separate from the evaluation trials.
- analysis/Protocol.json reproduces the protocol used on the host.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
