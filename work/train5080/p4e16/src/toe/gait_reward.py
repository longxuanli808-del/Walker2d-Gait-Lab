"""Select the unchanged 4E.9/10, 4E.11, or 4E.12 reward at each endpoint."""
import h_reward
import v3_reward
import v4_reward
from reference import feet, touches


def Walk(env, stage):
    if stage == "H":
        return h_reward.Walk(env, "heel1")
    if stage == "V4":
        return v4_reward.Walk(env, "heel1")
    if stage not in ("V3", "U"):
        raise ValueError(stage)
    wrapper = v3_reward.Walk(env, "heel1")
    if stage == "U":
        # Keep the last stage of the V3 curriculum for the whole continuation.
        # Restarting at 11 cm would itself change the reward.
        wrapper.ticks = len(v3_reward.LIMITS) * v3_reward.INTERVAL
    return wrapper
