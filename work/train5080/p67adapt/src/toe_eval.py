"""Screen persistent toe support with unsupported time recorded separately."""
from hashlib import sha256
from statistics import mean

import numpy as np

import detector
import heel
from measures import CHECKS, inspect_walk

STARTS = range(2920000, 2920020)


def capture(model, norm, stage, seed, checkpoint, out, panel):
    """Replay from a reloaded checkpoint. Match 4E.13/14 raw telemetry formats."""
    import gymnasium as gym
    import sensors
    from sample import TASK, action, publish

    assert panel == STARTS and checkpoint['steps'] in (2000000,4000000,6000000,8000000)
    assert model.num_timesteps==checkpoint['steps']
    assert not norm.training and not norm.norm_reward
    traces = {}
    rows = []
    with gym.make(TASK) as env:
        g = env.unwrapped
        probe = sensors.ForceProbe(g)
        g._step_mujoco_simulation = probe.step
        for start in panel:
            obs, _ = env.reset(seed=start)
            probe.n = 0
            pos, vel = [g.data.qpos.copy()], [g.data.qvel.copy()]
            acts, rewards = [], []
            for _ in range(1000):
                a = action(model, norm, obs)
                obs, reward, term, trunc, _ = env.step(a)
                pos.append(g.data.qpos.copy())
                vel.append(g.data.qvel.copy())
                acts.append(a)
                rewards.append(float(reward))
                if term or trunc:
                    break
            assert term or trunc
            t = len(acts)
            dt = t * .008
            dx = float(pos[-1][0] - pos[0][0])
            z = probe.traced()
            assert len(z) == 4*t
            for tag, values in [('p', pos), ('v', vel), ('a', acts), ('r', rewards), ('f', z[:, :5])]:
                traces[tag+str(start)] = np.array(values, dtype='<f4')
            rows.append(dict(start=start, steps=t, full=bool(trunc and not term), terminated=bool(term),
                             truncated=bool(trunc), seconds=dt, distance=dx, speed=dx/dt,
                             stock_return=sum(rewards), effort=float(np.mean(np.sum(np.square(acts), axis=1))),
                             angle=float(np.mean(np.abs(np.rad2deg(np.array(pos)[1:, 2])))),
                             initial_hash=sha256(pos[0].tobytes()+vel[0].tobytes()).hexdigest()))
    trace = out/'trajectories.npz'
    tmp = trace.with_suffix('.partial')
    with tmp.open('xb') as file:
        np.savez_compressed(file, **traces)
    tmp.replace(trace)
    meta = dict(stage=stage, train_seed=seed, steps=checkpoint['steps'], starts=list(panel),
                episodes=rows, mg_N=probe.mg, sha256=sha256(trace.read_bytes()).hexdigest(),
                checkpoint=checkpoint)
    publish(out/'trajectories.json', meta)
    result = summarize(meta, trace)
    result.update(seed=seed, stage=stage, steps=checkpoint['steps'], trace_sha256=meta['sha256'],
                  checkpoint=checkpoint)
    publish(out/'score.json', result)
    return result


def summarize(meta, trace):
    """A missing heel measurement disqualifies the panel. Keep the walking counts intact."""
    rows = detector.score(meta, trace)
    assert len(rows) == 20 and [r['start'] for r in rows] == meta['starts']
    assert len({r['initial_hash'] for r in rows}) == 20
    with np.load(trace, allow_pickle=False) as data:
        for r in rows:
            key = str(r['start'])
            q, z = data['p'+key], data['f'+key]
            inspect_walk(r, q, z, 'reference')
            r['strict_walk'] = bool(r['gait'])  # Unsupported time is descriptive.
            r['persistent_toe'] = None
            if not r['gait']:
                assert r['symptom'] is None
                continue
            try:
                posture = heel.inspect(dict(r), q, z)
            except ValueError as exc:
                if str(exc) == 'Passing walk lacks three complete usable stances per foot':
                    continue
                raise
            r.update({k: posture[k] for k in heel.FIELDS})
    good = [r for r in rows if r['gait']]
    missing = sum(r['symptom'] is None for r in good)
    event_n = sum(r['symptom'] is True for r in good)
    return dict(rows=rows, total=len(rows), full=sum(r['full'] for r in rows),
                walking=len(good), strict_walks=sum(r['strict_walk'] for r in rows),
                symptom_n=event_n, unscored=missing, rate=event_n/len(good) if good and not missing else None,
                eligible=len(good)>=16 and not missing and event_n*10>=3*len(good),
                fast_short_n=sum(r['fast_short'] is True for r in good),
                hard_landing_n=sum(r['hard_landing'] is True for r in good),
                speed=mean(r['post_speed'] for r in good) if good else None,
                unloaded=mean(r['unloaded'] for r in good) if good else None,
                checks={k: sum(bool(x[k]) for x in rows) for k in CHECKS})
