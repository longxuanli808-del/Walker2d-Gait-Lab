# Walker2d · A controlled test of staged heel lowering

Phase 4E.11 · H versus V3 · One training seed (47401)

**Question.** Does a staged target for the torso and heel improve loaded foot posture beyond an equal continuation of H while retaining walking and avoiding rapid short steps?

## Starting point

Both branches resume the **same** +10M H model from Phase 4E.10. The +10M counter starts at the C policy selected at 8M. Each branch adds 8M transitions. The displayed endpoint is +18M after C. The torso root height must reach 1.23 m or lower for the foot geometry to permit 2 cm heel clearance. The observed H starting policy stayed above that height in all previously held-out passing walks. The preceding action replay also found no 2 cm bonuses in the deterministic H development walks.

## Reward comparison

| Added training in this run | Displayed count | H control | V3 heel target | V3 torso ceiling |
|---|---|---|---:|---:|
| 0 to 2M | +10M to +12M | Unchanged H | 11 cm | 127.5 cm |
| 2M to 4M | +12M to +14M | Unchanged H | 8 cm | 124.5 cm |
| 4M to 6M | +14M to +16M | Unchanged H | 5 cm | 121.5 cm |
| 6M to 8M | +16M to +18M | Unchanged H | 2 cm | 118.5 cm |

These are soft training targets. V3 combines smooth credit for lowering the heel and torso with credit for keeping the heel low for two loaded samples. The original 2 cm bonus condition remains present throughout. V3 also extends the duration of stance credit to reduce incentives for interrupting support. These changes are assessed together. The experiment cannot assign the result to one component. No external force, action correction or motion clip controls either policy.

The arm identifiers are heel0 (H, current reward) and heel1 (V3, staged reward). The last sentence about U and H in the inherited criteria block in Protocol.json uses historical arm names. It means control and intervention, respectively. The frozen intervention field, code and filenames define the actual arms.

## Controls and checks

Both branches retain the saved policy, value network, optimizer and observation and return statistics. Both start new episodes with matched random seeds. Saved checkpoints omit in-flight physics and RNG states. CPU PPO, 128 environments per arm, four workers, 50 ticks per rollout (25 at each 2M boundary), batch size 256, ten epochs and fixed learning rate 0.000075 are shared. The curriculum clock counts every tick across episode resets.

- Restored model SHA-256 `b7ab77e515f57644b0256288ad5bf0c87ddd51b54d0c9c5346624a2ef8a44a24`
- Restored normalization SHA-256 `f51bb2a71e31424fb3f4c9bfbd0429379c98b220dfbdb9b628b78489861ee31c`
- Initial parameter digest, shared by both branches `4868a0018993af49f884b63c666ae3298b41cf1d1883dc9a35f883ceffd8e14b`
- First 6,400 transitions, joint digest of observations, actions, episode starts and value predictions `15d71a574cbd4c8ea9791d62e86f395c6dde67adff30117ad8fa767847da3ec3`. Both digests matched and the corresponding reward-inclusive digests differed.
- Replayed 2,000 actions on two historical trajectories before launching. The H reward was numerically identical to the original at every step. Poses remained unchanged across H and V3. Rechecked the source counts on 20 development starts against the archived H endpoint.

## Evaluation

The sole primary endpoint is +18M on new starts 530000–530019. A development series on 481000–481019 is descriptive. The preview starts at 483000. All trial failures remain in the walking denominator. A failed walk cannot resolve a symptom.

The fixed gait screen requires an eight-second walk and all eleven checks. A complete stance counts as lowered when two consecutive loaded samples are at or below 2 cm. A walk is affected if either foot misses lowering in at least 80% of its eligible stances. At least three complete usable stances per foot are required. The foot load is a proxy and cannot establish pressure at the heel.

The source and the candidate must each produce at least 16 passing walks. At least ten pairs must pass from the same start within 0.20 m/s. At least 30% of matches must be affected initially and at most 10% after training, with no new hard landings. Compare H and V3 directly to assess the effect of the new reward beyond extra training. Rapid short steps require both more than five steps per second and median forward placement below 30 cm. Report their return among initially clear matches and separately among corrected matches. A single training seed cannot demonstrate reproducibility across seeds.

[Joint diagnosis](Joint-Diagnosis.md) · [Reward diagnosis](Reward-Diagnosis.md) · [Locked formula and thresholds](Protocol.json)
