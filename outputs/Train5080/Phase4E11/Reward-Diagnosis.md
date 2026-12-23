# Why the heel term can improve before the foot comes down

Walker2d-v5 · Phase 4E.11 · Historical action replay under the previous H reward

At +10M the continuous heel term paid **1.220 points per control tick** on average, up from 0.474 at +2M. The two-sample 2 cm bonus never activated on either H replay. A higher return under H can therefore coexist with persistent toe support. The joint analysis identifies the high torso position as a geometric limit in those walks.

## How the replay was verified

For each stored development trial passing the walking screen, the audit reset the stock environment to its original start and applied its recorded actions. Every simulated position matched the archived float32 positions over all 1,000 control ticks. The statistics use the final 875 ticks (7 s). The code checks the sum of the signed components for every scored tick. The 4E.10 data use starts 481000–481019 and the B reference uses 460000–460019. Subsets that pass walking differ across policies.

## Contributions per tick before reward normalization

| Component | H +2M | H +10M | U +10M | B 6M |
|---|---:|---:|---:|---:|
| Stock reward less forward velocity | 0.9972 | 0.9969 | 0.9970 | 0.9979 |
| Speed tracking | 1.9955 | 1.9870 | 1.9377 | 1.9897 |
| Torso angle cost | -0.0066 | -0.0044 | -0.0065 | -0.0413 |
| Instability cost | -0.0163 | -0.0370 | -0.0248 | -0.0064 |
| Alternating stride credit | 0.7932 | 0.8788 | 0.8834 | 0.2748 |
| Air time cost | -0.0019 | -0.0013 | -0.0000 | -0.0021 |
| Other motion terms, net | 0.4233 | 0.4229 | 0.4425 | 0.3180 |
| Core subtotal | 4.1842 | 4.2430 | 4.2294 | 3.5305 |
| Loaded heel credit | 0.4737 | 1.2197 | 0.2906 | 3.2069 |
| Total under H | 4.6579 | 5.4627 | 4.5199 | 6.7374 |

Other motion terms include single support, swing progress, slip, delayed alternation, double support and imbalance. The stock component includes control cost. Each replay uses the same H formula. U and B values are counterfactual scores on earlier policies. Their training rewards differed.

## When the 2 cm bonus fired

| Model | Walks | Control ticks | Loaded foot samples | At most 2 cm | Two consecutive low samples | Paid bonus | Age taper at zero |
|---|---:|---:|---:|---:|---:|---:|---:|
| H +2M | 15/20 | 13,125 | 13,245 | 0 | 0 | 0 | 2,548 |
| H +10M | 20/20 | 17,500 | 17,160 | 0 | 0 | 0 | 110 |
| U +10M | 16/20 | 14,000 | 14,397 | 0 | 0 | 0 | 3,924 |
| B 6M | 20/20 | 17,500 | 17,455 | 5,578 | 4,947 | 4,947 | 651 |

H reads the contact solution from the last physics substep. Each loaded foot must support at least 5% of body weight. Bonus counts are sample pairs ending at that tick with positive progress and age weight. The H age taper is zero from the 28th consecutive loaded tick onward. A tick can have two loaded feet. The assessment instead samples the first substep and scores complete stances. These denominators are different.

## What this supports

The prior H gradient rewards modest heel lowering even when the final bonus stays out of reach. The earlier B walker supplies a useful feasibility check because the H bonus does activate on its recorded movements. B also receives less alternating stride credit and more posture cost under the same formula. These patterns suggest a possible trade-off, but comparing different policies and starts cannot identify a causal conflict.

The replay measures deterministic evaluation trajectories. Exploratory actions, early falls and transient postures can generate low samples during optimization. The new run logs those events separately. Training counts alone cannot certify normal walking or a repair.

[Joint geometry](Joint-Diagnosis.md) · [Recorded component totals and input hashes](Reward-Audit.json) · [Comparison design](Design.md)

## Why low heel samples can appear during training

Training counts include starting postures. During the first 1,000 ticks per environment the following counts use the last physics substep and the first 20 updates of each branch. Each numerator counts pairs of consecutive low samples under load and each denominator counts all loaded foot samples. The third update spans the one-second boundary and is shown separately.

| Arm | Ticks 1–100 | Ticks 101–150 | Ticks 151–1,000 | Early terminations during these updates |
|---|---:|---:|---:|---:|
| H | 12,287/16,144 | 0/5,865 | 0/107,469 | 0 |
| V3 | 12,266/16,118 | 0/5,870 | 0/107,576 | 0 |

On the shared H +10M deterministic development trajectories, there were 1,905/2,892 loaded samples ending a low pair in the first second and 0/17,167 in the remaining seven seconds. These counts use the first physics substep with no pair spanning the boundary. The reported walking test excludes the first second, requires complete stances and evaluates each side separately. Brief startup contact is insufficient evidence of repair. This timing check is descriptive and does not estimate the cause of every training contact.
