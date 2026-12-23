# Rapid short steps | Phase 4

The test asks whether changing the reward reduces rapid short steps while both policies still walk at comparable speeds. This study measures the initial repair. It does not test recurrence after another edit.

## Single-model discovery

The archived 2M policy from exploration (seed 7302) walked on 19 of 20 fresh starts. All 19 walking trials showed the target fault. Median cadence was 5.17 steps/s and forward foot separation at touchdown was 15.77 cm. These are repeated tests of one model found retrospectively. It cannot be substituted for a failed R0 or paired with a different R1. [Discovery trials](Calibration/Discovery-7302.csv).

## Reading the results

R0 credits accepted alternate steps. R1 scales that credit by elapsed time and forward placement. Each pair starts with matched weights and a shared training seed. Each arm learns its own policy from scratch. The 20 resets are matched within a pair and disjoint across pairs. An incomplete or nonwalking trial stays in the walking denominator and has no target label.

Each arm must walk on at least 16/20 starts. At least 10 starts must be jointly walkable within 0.20 m/s. The same trial must exceed five verified alternating steps per second and have median forward placement under 30 cm to count as a fault. A passing comparison requires at least 30% faults in R0 and at most 10% in R1, a mean cadence drop of at least 0.5 steps/s, a mean placement gain of at least 5 cm and no newly introduced hard landings on matched starts. These limits are task-specific.

The 2M pilot and two 10M validations must each pass before independent motion review. A failed pilot stops both validations. A conditional 4M diagnostic uses a different seed and cannot replace any endpoint. Differences between the pilot and the diagnostic cannot be attributed solely to duration.

[Historical studies and unsuccessful attempts](Exploration/Inventory.md) · [Coordinate and contact audit](MotionAudit/Audit.md) · [Contact timing and exclusions](MotionAudit/Intervals.md)

## 4E · Standard PPO policy

Both arms use a standard multilayer perceptron. [Protocol](Protocol.json).

**NOT QUALIFIED** · [Report](Phase4E-Report.md) · [All trials](Phase4E-Episodes.csv) · [Reproducibility archive](Phase4E-Records.zip)

| Training seed | Role | Steps per arm | R0 walks | R1 walks | Matched | Matched fault counts R0 → R1 |
|---|---|---:|---:|---:|---:|---|
| [17401](Review/17401/review.html) | Pilot | 2M | 0/20 | 0/20 | 0 | Unassessable |
| [18401](Review/18401/review.html) | Diagnostic only | 4M | 0/20 | 20/20 | 0 | Unassessable |

Walking is assessed before symptoms. Load share and unsupported time are medians across complete trials, including walking failures. Speed, cadence and placement are medians across qualifying walks only. A dash indicates an undefined measure.

| Seed | Arm | Complete | Weaker foot share | Unsupported | Walking speed (m/s) | Cadence (steps/s) | Placement (cm) | Faults / walks |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 17401 | R0 | 20 | 10.67% | 22.47% | — | — | — | — |
| 17401 | R1 | 20 | 38.07% | 10.54% | — | — | — | — |
| 18401 | R0 | 20 | 3.23% | 21.97% | — | — | — | — |
| 18401 | R1 | 20 | 45.58% | 0.13% | 1.32 | 2.67 | 34.87 | 0/20 |

## 4E.2 · PPO policy with shared left and right parameters

Use the same bilateral actor, critic and pooled input statistics in both arms. Exchanging the two leg input blocks exchanges the action means. No forced timing, clock, demonstration, or scripted control. Compared with p4e01, only the paired model architecture and pooling changed in addition to using new seeds. No pooling across studies. [Protocol](../Phase4E2/Protocol.json).

**NOT QUALIFIED** · [Report](../Phase4E2/Phase4E2-Report.md) · [All trials](../Phase4E2/Phase4E2-Episodes.csv) · [Reproducibility archive](../Phase4E2/Phase4E2-Records.zip)

| Training seed | Role | Steps per arm | R0 walks | R1 walks | Matched | Matched fault counts R0 → R1 |
|---|---|---:|---:|---:|---:|---|
| [27401](../Phase4E2/Review/27401/review.html) | Pilot | 2M | 0/20 | 20/20 | 0 | Unassessable |
| [28401](../Phase4E2/Review/28401/review.html) | Diagnostic only | 4M | 19/20 | 18/20 | 17 | 0 → 0 |

Walking is assessed before symptoms. Load share and unsupported time are medians across complete trials, including walking failures. Speed, cadence and placement are medians across qualifying walks only. A dash indicates an undefined measure.

| Seed | Arm | Complete | Weaker foot share | Unsupported | Walking speed (m/s) | Cadence (steps/s) | Placement (cm) | Faults / walks |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 27401 | R0 | 14 | 49.60% | 4.90% | — | — | — | — |
| 27401 | R1 | 20 | 49.67% | 1.29% | 1.32 | 2.71 | 35.27 | 0/20 |
| 28401 | R0 | 19 | 48.37% | 0.00% | 1.32 | 2.76 | 40.03 | 0/19 |
| 28401 | R1 | 18 | 49.59% | 1.76% | 1.33 | 3.47 | 35.96 | 0/18 |

## Interpretation limits

Failure to produce a walking R0 with the target fault leaves the repair effect unresolved. Rapid hopping on one side is a different failure. No pair is promoted solely on the basis of one good R1. Keep these development attempts separate and report all of them. The anonymous replays support independent review. Creating them does not complete that review.
