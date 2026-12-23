# Do Reward Fixes Survive Task Adaptation? Evaluating Repair Retention and Failure Recurrence in LLM-Guided Reward Design

**Study roadmap for review · 15 December 2026 · Training paused**

When a language model edits a reward to improve speed tracking, does access to a previous repair record reduce the return of the same gait fault while preserving walking and improving the new task?

This working outline maps the [original study design](../AutoConference-Research-Plan.pdf) onto nine stages. The two-sided walking requirement and the proposed pilot stop rule below are revisions for review. The archived experiments retain their original scoring rules.

| Stage | Work | Evidence needed to advance | Status |
|---|---|---|---|
| 1. Infrastructure | Isolate the Python environment, verify MuJoCo, PPO, save and reload, and benchmark CPU and GPU. | Repeatable runs, logs and replay. | Complete |
| 2. Planar walking | Train Walker2d with the stock and gait-shaped rewards. Keep the same physics for comparisons. | A reference that walks forward and a replay aligned with the skeleton and contacts. | Reference available |
| 3. Verify walking | Check stable progress, alternating foot lead, weight transfer, swing clearance, placement symmetry, flight time and loaded slip. Review anonymized clips. | Agree on task limits and validate them against held-out examples across training seeds. | Reopen for calibration |
| 4. Build repair cases | Study rapid short steps and high landing loads separately. Establish the fault under R0 and verify its reduction under R1. | Both versions walk. Each case replicates across independent training seeds. | Paused. No case cleared for the main study |
| 5. Lock the experiment | Freeze the reward versions, scoring code, input histories, speed schedule, training budget and held-out starts. | Verify that the policy receives the target speed and can respond to changes. Check that exposing the target preserves the repair. | Planned |
| 6. Compare four conditions | Branch from the same R1 reward. Change the information given to the reward editor. Train matched policies. | Matched seeds and budgets, all edits and errors logged. | Planned |
| 7. Measure recurrence | Blind-score each fit on common unseen starts. Compare old faults, new failures, gait and speed error. | Raw counts, paired differences and success rates including failed runs. | Planned |
| 8. Test 3D transfer | If time permits, repeat one qualified case in Humanoid using its own validated contact and gait measures. | Separate 3D results. A 3D avatar on a planar trajectory is a visualization only. | Optional after 2D |
| 9. Report and reproduce | Rebuild tables from raw traces, review counterexamples, document resources and limitations, and prepare the English paper and materials. | A reproducible package and a reviewed manuscript. Allow time for submission and reviewer responses. | Planned |

## The walking requirement

Apply the same basic walking criteria in every condition. Keep the target fault separate from the definition of walking so that a walking policy can exhibit the fault. For rapid short steps, establish frequent real landings **and** short forward placements. For landing loads, localize the force peak to a verified touchdown. A fast sequence of contact changes or a high load elsewhere in stance is insufficient on its own.

A stationary, falling, dragging or hopping policy fails the task. Retain it in the overall failure denominator. If the old fault cannot be assessed, record that outcome separately. A successful repair requires walking and a reduction in the original fault. A recurrence requires confirmed presence at R0, repair at R1 and a return of the same fault after the next edit at R2.

**Proposed stopping rule.** If either arm fails the walking prerequisite at pilot review, investigate before allocating long validation runs. Use fresh starts to check any thresholds calibrated after seeing the old results. Keep the original two-million-step pilots and ten-million-step validations distinct. A short-run failure does not predict the final result.

## Comparison design

- **U** keeps the R1 reward unchanged and retrains to measure recurrence from training variation.
- **C** gives the editor the current reward, feedback, walking rules and new speed-tracking objective.
- **H** adds a chronological history of the fault and repair.
- **F** organizes the same facts as H by symptom, evidence, change, verification and side effects.

The original design retrains PPO from scratch with matched seeds across branches. A shared pretrained policy would answer a separate adaptation question. If tested, start each arm with the same policy and observation normalization and label the experiment separately.

Plan for two training seeds per condition and 20 held-out starts per fit. Three independent cases would give 24 policy fits. Two cases would give 16. The 20 starts measure variation within a fit. They are not 20 independent training seeds. Compare F with C for the effect of giving a structured history, F with H for the effect of format, and C with U for the background risk of retraining. Report failure rates alongside recurrence.

## Evidence at the pause

- [Phase 3 replay](Phase3/Phase3-Replay.html) · Select training seed 101 and 10,000,000 steps, right-hand B panel. In the separate [diagnostic review](Phase4C/Phase3-Walking-Review.csv), the policy alternated the lead foot 20 times in each seven-second scoring interval across all 20 starts. Mean speed was 1.317 m/s. Mean trial-median forward placements were 45.0 cm right and 29.1 cm left. The original screen passed 20/20. The later exploratory symmetry rule passed 0/20. This is a useful reference with residual asymmetry.
- [Phase 4 audit](Phase4C/Historical-Stride-Audit.html) · All nine earlier repair arms missed the added stride screen. The original reduction in unsupported time is still measurable. It is insufficient evidence of a walking repair.
- Phase 4B · Pair 4 at 1,740,800 steps, proposed repair. No left contact appeared in the last 155 frames of the 25 fps preview. The weaker side contributed 5.8% of normal impulse after warm-up. This preview is an interim failure.
- [Phase 4C pilot](Phase4C/Phase4C-Report.html) · The first launch stopped on a missing preview field and was excluded. The restarted first pair completed 20 diagnostic starts per arm. Both arms failed the full walking screen on all starts. R1 averaged 0.005 m/s. No valid matched comparison was available. The second pilot is incomplete.

**Pause record.** The last published R0 and R1 counts for 4B pair 4 were 4,166,400 and 4,064,000 steps. For 4C pair 2 they were 940,800 and 908,800 steps. Both process trees are held in Windows memory. Rebooting would discard in-memory progress beyond the latest saved checkpoints. No restart is scheduled.
