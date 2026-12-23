# Walker2d · Excess flight · Phase 4E.13
Open outputs/Train5080/Phase4E13/Replay.html for the five R1 checkpoints alongside R0. Review Phase4E13-Report.md for matched comparisons. The original 2M trial, the resumed run and all unsuccessful evaluations are preserved.

To verify the archived training records and rescore 180 stored trajectories offline, use Python 3.12 and NumPy. Run these commands from the extracted folder.

    cd work/train5080/p4e13
    python3 -B collect13.py --verify-only
    python3 -B report13.py
    python3 -B secondary13.py
    python3 -B play/build.py

Verification reads numeric arrays with pickle loading disabled. The original model files and normalization states are included for provenance. Rescoring does not require opening them.

The extension uses training seed 37401. The experiment restored the original 2M R1 model, optimizer and normalization data. Random sequences and episodes restarted at 2M. The same Windows processes were suspended near step 3,651,200 and later resumed in memory. The elapsed time and cumulative speed in the raw log include the pause. The first training row records the restored model. The evaluation uses fixed snapshots at 2M intervals. R0 is a frozen 2M reference. The 8M result is exploratory. Only 10M is the prespecified extension endpoint. No additional training seeds were run.
