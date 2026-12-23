# Walker2d · Phase 4E.20 development

This run covers steps 1–5 only. There is no confirmatory seed test, toe repair, new rapid fit or Phase 5 experiment. Historical decisions remain archived. The new scores are retrospective. Training and reanalysis use the same revised detector.

## Common gait and independent outcomes

Score the last 7 seconds of each 8 second episode. Keep all 20 starts per panel. Check completion, forward progress, speed, foot load, posture, impulse balance, true alternating support, sustained slip, dragging, regularity, exchange of lead, clearance and relative symmetry. Count a forward placement by its direction with a 0.01 mm numerical tolerance. Require a lifted swing with opposite support for timed footfalls. Remove the former 10 cm and 15 cm absolute placement filters from gait eligibility. Keep the 25% relative symmetry limit. The three task labels are separate. No secondary symptom vetoes a target. Keep the existing 20% unsupported-time ceiling only for the flight comparison and report basic walking separately. Use the paired rules in compare19.py for the historical screen.

Check positive and negative gait fixtures. Re-score available Phase 3 and Phase 4 trace panels, including repeated checkpoint tests, under both versions. Preserve the old decisions and test for agreement on the 4E.19 paired outcomes before comparing the new ones. Leave rapid reward V3 and its saved weights untouched.

## Toe control screen

Train T0 from scratch with the unchanged base reward on three development seeds 840001, 841001 and 842001. Use only development starts 1840000–1840019. Evaluate 2M, 4M, 6M and 8M. The 8M screen requires 16/20 valid walks, measurable heels on every valid walk and at least 30% persistent toe support among them. A flag means either foot lacked two consecutive loaded samples at or below 2 cm during at least 80% of its usable stances. Retain all three attempts. Earlier measurements are descriptive. Do not start T1 or use new validation starts.

## Flight training comparison

Match seeds 830001–830003 to the 4E.19 F0 reference and F1 fixed cost (A), rescoring their raw traces. Train B from step zero. Multiply only the extra unsupported-foot cost by the fraction of the first 2M transitions collected, capped at one. The ramp advances every 128 transitions and carries across episode resets. Keep all other reward terms, physics and optimizer settings. Check identical initial weights and first rollout observations, actions, episode starts and values. Evaluate on the same development starts 1830000–1830019. Each 8M fit reloads its own 2M checkpoint, including optimizer and normalization.

Compare A and B separately to F0. Require 16/20 eligible walks on each side, at least ten same-start pairs within 0.20 m/s and 16/20 repair walks at or below 10% unsupported time. Require reductions of at least 5 percentage points and 50% relative. Show the continuous baseline, events over 10%, and effects on shared starts among all three arms separately. No estimate is available on failed walks. Empty matches are never zero effects. The 10% event flag is descriptive for F0.

## Compute

CPU PPO, 128 environments per fit, four physics workers, 50-step rollouts with a partial rollout at 2M boundaries, batch size 256, ten epochs per update and learning rate 0.0003. Run up to three fits concurrently. Six new fits of 8M transitions total 48M. Earlier controls add no new training steps. These development comparisons cannot establish out-of-sample stability.
