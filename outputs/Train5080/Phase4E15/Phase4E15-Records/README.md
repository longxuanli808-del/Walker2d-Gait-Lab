# Walker2d · Excess flight · Phase 4E.15 · R0 learning-rate pilot

Open outputs/Train5080/Phase4E15/Replay.html locally in a web browser. Pick 6M for the common starting model and 8M or 10M for side-by-side motion. Preview seed 406000 is separate from the evaluation starts. See Phase4E15-Report.md for all eligibility criteria and empirical results.

Plan A used the original R0 reward, the 6M policy, value estimator, Adam state and normalization statistics from 4E.14. It reduced the learning rate from 0.0003 to 0.0001 for the remaining 4M steps. The archived 6M checkpoint is identical to the original. The first Plan A row records the learning rate configured for the next update. Training intervals, falls, and episode counters are cumulative within each source run. The historical run continued through 6M without an interruption there. Plan A restarted episodes and random streams at 6M. This comparison cannot establish the effect of learning rate alone.

Training seed 37401. The primary endpoint uses 10M steps and the original 20 held-out evaluation starts. The results for those starts were already known for 4E.14. The other 20 endpoint starts are a separate descriptive check. The 220 Plan A records plus 80 historical records include repeated starts. Only one training seed was used.

The training intervals file summarizes stochastic training rollouts separately from deterministic evaluations. It assigns completed episodes and early endings to the interval in which they ended. Each mean uses all 313 PPO iterations in that two-million-step interval with equal weight.

## Rebuild offline

Use Python 3 with NumPy and Matplotlib. Run from the extracted directory.

    cd work/train5080/p4e15
    python3 -B collect15.py --verify-only
    python3 -B report15.py
    python3 -B play/build.py
    python3 -B package15.py --training-only

The verification and reporting tools read numeric arrays, archive hashes and JSON metadata. They do not deserialize policies or normalization files. No remote access or training is needed.
