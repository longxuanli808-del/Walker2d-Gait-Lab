# Phase 4C · Walker2d-v5

Open Phase4C-Report.html for the latest verified snapshot. The header records the number of completed pairs or the final decision. Only completed pairs are included.

For an offline check, extract the entire archive. From that directory run `python3 -B verifyc.py .` with Python 3.10 or later. The verifier reconstructs the gait and force metrics from stored poses and forces with the Python standard library. It checks episode records, paired sample counts and verdicts. It never loads a policy or executes archived training code. SHA256SUMS records archive file hashes.

- Phase4C-Checks.csv records each check, its threshold, passes, misses and missed reset IDs per arm. Incomplete trials count as misses. Multiple criteria can fail together.
- Phase4C-Episodes.csv retains every start and failed criterion. Empty measures are unavailable. Forward placements and clearances use metres. A negative placement is a landing behind the other foot. Time shares and asymmetry are fractions. Step asymmetry is undefined if either side lacks a positive median. The 3% and 10% contact sensitivity columns describe the legacy screen only.
- Phase4C-Pairs.csv reports candidate events among matched starts. The matched columns use both arms’ common full, eligible, pace-compatible starts. The mean and observations columns summarize available stride measurements per arm across the evaluation starts. The legacy counts retain the previous walking definition.
- Phase4C-Compute.csv records elapsed training time and resource samples separately per arm. Concurrent job durations overlap.

The first second of each 8 s episode is excluded from scoring. Foot force is sampled at 500 Hz, position at 125 Hz. The alternating lead, step placement, symmetry and clearance checks are separate from alternating weight bearing. Their engineering thresholds are exploratory. These experiments do not establish recurrence after a later reward edit.
