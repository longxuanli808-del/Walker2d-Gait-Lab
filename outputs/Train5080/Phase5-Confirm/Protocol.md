# Rapid short steps | Independent command check

This follow-up tests the 1.25× command gain selected in the exploratory comparison. It keeps the original unit-gain assessment intact. Use the frozen Rapid-Variant policy with training seed 710002 from the end of the 6M extension. Keep normalization statistics frozen and scale only the normalized command deviation around 1.30 m/s. Do not change physical target speeds, actions, policy weights, rewards or optimizer settings.

Use exactly 20 previously unused simulator resets, numbered 64010000 through 64010019, once each. Even resets receive the slow command first and odd resets receive the fast command first. Start and end at 1.30 m/s. The middle two blocks use 1.10 and 1.50 m/s. Each block lasts two seconds. The previous screen and reserved Phase 7 panel are separate from this set.

Keep the original trial rule. Each success requires a valid walk, no rapid short steps, speed MAE at most 0.15 m/s and a fast-minus-slow speed gap of at least 0.15 m/s. Use full precision. Failed walks stay in the denominator. Other symptoms cannot veto a trial. Require at least 16 of 20 joint successes. Rescore the saved telemetry and check the original archive, preservation, review and parity requirements. No alternate gains, checkpoint selection or retries on this panel.

This measures command following under a calibrated input at one fixed training seed. Phase 6, if eligible, starts separately from the original repaired model. Keep the calibration out of the four comparison arms and editor inputs. This check cannot establish whether reward editing prevents recurrence.
