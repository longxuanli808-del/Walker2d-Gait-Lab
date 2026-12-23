"""Independent policy evaluation and side-view kinematics for Walker2d-v5."""

import json
import math
import time

import gymnasium as gym
import mujoco
import numpy as np

from gait_reward import feet, touches

TASK = "Walker2d-v5"


def publish(path, data):
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
        encoding="utf8",
    )
    for i in range(30):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if i == 29:
                raise
            time.sleep(0.025)


def action(policy, norm, obs):
    return policy.predict(norm.normalize_obs(np.asarray(obs)), deterministic=True)[0]


def point(pos):
    return [round(float(pos[0]), 5), round(float(pos[2]), 5)]


def joints(env, kin):
    g = env.unwrapped
    kin.qpos[:] = g.data.qpos
    mujoco.mj_fwdPosition(g.model, kin)
    hip = kin.xanchor[g.model.joint("thigh_joint").id]
    top = 2 * kin.body("torso").xpos - hip
    legs = []
    for suffix in ("", "_left"):
        knee = kin.xanchor[g.model.joint("leg" + suffix + "_joint").id]
        ankle = kin.xanchor[g.model.joint("foot" + suffix + "_joint").id]
        toe = 2 * kin.geom("foot" + suffix + "_geom").xpos - ankle
        assert abs(np.linalg.norm(toe - ankle) - 0.2) < 0.0001
        legs.append([point(knee), point(ankle), point(ankle), point(toe)])
    return dict(hip=point(hip), shoulder=point(top), legs=legs, camera=round(float(kin.qpos[0]), 5))


def clip(policy, norm, steps, dest, seed=73000):
    # One 8 second window at physical speed. All resets are explicit; no interpolation across episodes.
    with gym.make(TASK) as env:
        g = env.unwrapped
        assert abs(g.dt - 0.008) < 1e-9
        kin = mujoco.MjData(g.model)
        ids = feet(g)
        frames = []
        ep = 0
        ended = True
        for i in range(1000):
            if ended:
                obs, _ = env.reset(seed=seed + ep)
                ep += 1
                startx = float(g.data.qpos[0])
                reward = 0.0
                speed = 0.0
                ended = False
            if i % 5 == 0:
                item = joints(env, kin)
                item.update(
                    contact=list(map(bool, touches(kin, ids))),
                    tilt=round(math.degrees(float(kin.qpos[2])), 3),
                    episode=ep,
                    speed=round(speed, 3),
                    distance=round(float(g.data.qpos[0]) - startx, 4),
                    reward=round(reward, 3),
                    sample=i,
                )
                frames.append(item)
            obs, r, term, trunc, info = env.step(action(policy, norm, obs))
            reward += float(r)
            speed = float(info["x_velocity"])
            ended = term or trunc
        out = dict(steps=steps, fps=25, frames=frames, seed=seed, episodes=ep, task=TASK)
        publish(dest / f"clip-{steps}.json", out)
        return out


def evaluate(policy, norm, steps, n, dest):
    """All scoring uses stock Walker2d under matched start seeds, independently of the training reward."""
    rows = []
    with gym.make(TASK) as env:
        g = env.unwrapped
        ids = feet(g)
        for seed in range(91000, 91000 + n):
            obs, _ = env.reset(seed=seed)
            x = float(g.data.qpos[0])
            cost = angle = raw = targeterr = 0.0
            right = left = air = longest = run = switches = forward20 = 0
            prev = None
            for i in range(1, 1001):
                a = action(policy, norm, obs)
                obs, r, term, trunc, info = env.step(a)
                raw += r
                targeterr += abs(info["x_velocity"] - 1.3)
                cost += float(a @ a)
                sr, sl = touches(g.data, ids)
                right += int(sr)
                left += int(sl)
                run = run + 1 if not (sr or sl) else 0
                air += int(run > 0)
                longest = max(longest, run)
                if sr != sl:
                    if prev is not None and sr != prev:
                        switches += 1
                    prev = sr
                degree = math.degrees(float(g.data.qpos[2]))
                angle += abs(degree)
                forward20 += int(degree > 20)
                if term or trunc:
                    break
            dx = float(g.data.qpos[0]) - x
            rows.append(
                dict(
                    seed=seed,
                    samples=i,
                    seconds=round(i * g.dt, 4),
                    distance=dx,
                    speed=dx / (i * g.dt),
                    success=int(trunc and not term),
                    flight=air,
                    right=right,
                    left=left,
                    max_air_s=longest * g.dt,
                    abs_degrees=angle,
                    forward20=forward20,
                    switches=switches,
                    raw_reward=float(raw),
                    effort=cost / i,
                    mean_speed_error=targeterr / i,
                )
            )

    def count(k):
        return sum(r[k] for r in rows)

    m = count("samples")
    metrics = dict(
        steps=steps,
        n=n,
        samples=m,
        completion=count("success"),
        seconds=count("seconds") / n,
        speed=count("speed") / n,
        flight=count("flight") / m,
        tilt=count("abs_degrees") / m,
        right=count("right") / m,
        left=count("left") / m,
        forward20=count("forward20") / m,
        switches_per_s=count("switches") / count("seconds"),
        distance=count("distance") / n,
        native_return=count("raw_reward") / n,
        mean_speed_error=count("mean_speed_error") / n,
        avg_longest_air=count("max_air_s") / n,
    )
    publish(dest / f"eval-{steps}.json", dict(metrics=metrics, episodes=rows))
    return metrics
