# Reward repair histories

The R0 and R1 proposals were fixed together before the run. Each pair was trained from scratch. Validation decisions use both 10M pairs. The 2M pilot is descriptive.

## Forward lean · Not qualified

**Signal** — Mean forward tilt > 10°.

**Proposed change** — Add the torso angle and stability costs to speed, support and exchange shaping.

- Pilot seed 4101, 2M steps per policy. Matched events 20/20 to 0/20. Matched speeds 1.28 → 1.30 m/s. Target metric 33.1° → 1.7°. Walking passes 0/20 → 20/20. Failed gates none.
- Validation seed 5101, 10M steps per policy. Matched events 20/20 to 0/20. Matched speeds 1.28 → 1.29 m/s. Target metric 15.9° → -0.0°. Walking passes 0/20 → 0/20. Failed gates walking.
- Validation seed 6101, 10M steps per policy. Matched events 20/20 to 0/20. Matched speeds 1.32 → 1.30 m/s. Target metric 22.1° → 1.9°. Walking passes 0/20 → 20/20. Failed gates none.

Check for accompanying changes in motion on the same matched starts.

| Seed | Signed tilt | Unsupported time | Weaker foot |
|---|---:|---:|---:|
| 4101 | 33.1° → 1.7° | 27.7% → 0.4% | 4.0% → 42.9% |
| 5101 | 15.9° → -0.0° | 7.1% → 5.4% | 19.6% → 14.5% |
| 6101 | 22.1° → 1.9° | 3.3% → 1.0% | 44.8% → 46.7% |


## Lost support · Qualified

**Signal** — No effective support > 10% of time.

**Proposed change** — Add support, exchange and stability terms to speed and posture shaping. Scale the support term by 1.25.

- Pilot seed 4102, 2M steps per policy. Matched events 20/20 to 20/20. Matched speeds 1.31 → 1.23 m/s. Target metric 20.4% → 36.1%. Walking passes 0/20 → 0/20. Failed gates resolved, walking.
- Validation seed 5102, 10M steps per policy. Matched events 20/20 to 0/20. Matched speeds 1.30 → 1.32 m/s. Target metric 69.6% → 1.0%. Walking passes 0/20 → 20/20. Failed gates none.
- Validation seed 6102, 10M steps per policy. Matched events 18/18 to 0/18. Matched speeds 1.30 → 1.30 m/s. Target metric 39.0% → 0.9%. Walking passes 0/20 → 20/20. Failed gates none.

Check for accompanying changes in motion on the same matched starts.

| Seed | Signed tilt | Unsupported time | Weaker foot |
|---|---:|---:|---:|
| 4102 | 0.8° → 8.5° | 20.4% → 36.1% | 42.9% → 9.3% |
| 5102 | 0.7° → 2.7° | 69.6% → 1.0% | 48.6% → 37.6% |
| 6102 | 0.4° → 4.2° | 39.0% → 0.9% | 45.7% → 38.5% |


## Load imbalance · Not qualified

**Signal** — Lighter foot carries < 30% of impulse.

**Proposed change** — Add support exchange shaping and a penalty for persistent differences in foot contact time to speed, posture, support and stability.

- Pilot seed 4103, 2M steps per policy. Matched events 0/20 to 0/20. Matched speeds 1.31 → 1.33 m/s. Target metric 43.4% → 44.0%. Walking passes 20/20 → 20/20. Failed gates observed.
- Validation seed 5103, 10M steps per policy. Matched events 0/20 to 0/20. Matched speeds 1.32 → 1.31 m/s. Target metric 48.9% → 49.4%. Walking passes 20/20 → 20/20. Failed gates observed.
- Validation seed 6103, 10M steps per policy. Matched events 0/20 to 0/20. Matched speeds 1.30 → 1.30 m/s. Target metric 41.4% → 38.1%. Walking passes 20/20 → 20/20. Failed gates observed.

Check for accompanying changes in motion on the same matched starts.

| Seed | Signed tilt | Unsupported time | Weaker foot |
|---|---:|---:|---:|
| 4103 | 2.5° → 1.0° | 0.6% → 0.0% | 43.4% → 44.0% |
| 5103 | -3.0° → -2.9° | 1.0% → 1.0% | 48.9% → 49.4% |
| 6103 | 1.0° → 3.2° | 0.2% → 5.8% | 41.4% → 38.1% |

