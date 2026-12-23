# Archived action replay | R0 reward check

The same archived actions were replayed under each version of R0. No policy was trained or changed. Every state and termination was cross-checked. The difference in reward was confined to the alternating step term. The checkpoint names are from earlier studies. None of these trials count toward the new decisions.

Medians use complete trials after the first second. The event gain is the median of the within-trial median multipliers for nonzero credits. The pulse columns show mean credit per control step after decay, summarized by their median across starts. The foot movement and timing are held fixed within a replay. This check cannot predict what a new policy will learn.

| Archived model | Full trials | Event gain | Old pulse | New pulse |
|---|---:|---:|---:|---:|
| s7302-impact0-2M | 20/20 | 1.172 | 0.499 | 0.569 |
| s27401-cadence0-2M | 14/20 | 0.453 | 0.595 | 0.323 |
| s28401-cadence0-4M | 19/20 | 1.300 | 0.311 | 0.404 |

[Individual replays including incomplete trials](Reward-replay.csv) · [Frozen protocol](Protocol.json)
