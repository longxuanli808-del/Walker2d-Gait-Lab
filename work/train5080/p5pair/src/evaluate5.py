"""Phase 5 deterministic evaluation and independent scoring of saved telemetry.

The existing Walker2d detector scores 125 Hz positions and 500 Hz contacts.
A second check scores speed at full precision using the root coordinate.
Even trials receive the slow command first, odd trials the fast command first.
"""
from hashlib import sha256
from importlib import util
import json
from pathlib import Path
from statistics import mean

import numpy as np
import speed_task as speed


TRACKS = ('Rapid', 'Toe', 'Flight')


def _panel(track, starts, commands):
    starts = list(starts)
    if track not in TRACKS or type(commands) is not bool:
        raise ValueError('Expected Rapid, Toe or Flight and a Boolean command flag')
    if len(starts) != 20 or any(type(i) is not int or i < 0 for i in starts) or len(set(starts)) != 20:
        raise ValueError('Expected twenty distinct nonnegative integer reset seeds')
    return starts


def _write(path, data):
    raw = (json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n').encode()
    with path.open('xb') as stream:
        stream.write(raw)


def _gait_scores(meta, trace):
    # Give the frozen scorer its own namespace. Changing the start panel here
    # must never affect another invocation of the historical evaluator.
    name = meta['track'].lower() + '_eval'
    spec = util.spec_from_file_location(name, Path(__file__).with_name(name+'.py'))
    scorer = util.module_from_spec(spec)
    spec.loader.exec_module(scorer)
    scorer.STARTS = meta['starts']
    return scorer.summarize(meta, trace)


def _average(rows, key):
    return mean(row[key] for row in rows) if rows else None


def _aggregate(result):
    rows = result['rows']
    for r in rows:
        # A missing heel measurement can never count as a maintained repair.
        r['maintained'] = bool(r['gait'] and r['symptom'] is False)
        r['tracking'] = bool(r['gait'] and r['meets_speed'])
        r['joint'] = r['maintained'] and r['tracking']
    walks = [r for r in rows if r['gait']]
    full = [r for r in rows if r['full']]
    result.setdefault('unscored', 0)
    assert result['walking'] == len(walks) and result['full'] == len(full)
    assert result['symptom_n'] + result['unscored'] + sum(r['maintained'] for r in rows) == len(walks)
    result.update(
        maintained=sum(r['maintained'] for r in rows),
        tracking=sum(r['tracking'] for r in rows),
        joint=sum(r['joint'] for r in rows),
        falls=sum(r['terminated'] for r in rows),
        early=len(rows)-len(full),
        mae_m_s=_average(walks, 'mae_m_s'),
        response_m_s=_average(walks, 'response_m_s'),
        full_mae_m_s=_average(full, 'mae_m_s'),
        full_response_m_s=_average(full, 'response_m_s'),
        orders=[dict(order=k, total=sum(r['order']==k for r in rows),
                     walking=sum(r['order']==k for r in walks),
                     tracking=sum(r['tracking'] and r['order']==k for r in rows))
                for k in range(2)])
    return result


def summarize(meta, trace):
    """Reproduce every summary statistic from the saved raw arrays and metadata."""
    trace = Path(trace)
    starts = _panel(meta['track'], meta['starts'], meta['commands'])
    if sha256(trace.read_bytes()).hexdigest() != meta['sha256']:
        raise ValueError('Trajectory checksum mismatch')
    result = _gait_scores(meta, trace)
    if [r['start'] for r in result['rows']] != starts:
        raise ValueError('Unexpected evaluation order')
    with np.load(trace, allow_pickle=False) as data:
        for index, r in enumerate(result['rows']):
            key, steps = str(r['start']), r['steps']
            order = index % 2
            if r['order'] != order or not 1 <= steps <= speed.STEPS:
                raise ValueError('Incorrect command order or episode length')
            if r['full'] != (steps == speed.STEPS and r['truncated'] and not r['terminated']):
                raise ValueError('Incorrect completion flag')
            root = data['x'+key]
            if not np.isfinite(root).all() or not np.array_equal(
                    root.astype('<f4'), data['p'+key][:, 0]):
                raise ValueError('Positions and root trace disagree')
            expected = np.array([speed.target(t, order) for t in range(steps)])
            if not np.array_equal(data['c'+key], expected):
                raise ValueError('Commands do not match the schedule')
            r.update(speed.score(root, order, full=r['full'], walk=r['gait']))
    result.update(track=meta['track'], starts=starts, commands=meta['commands'],
                  trace_sha256=meta['sha256'])
    return _aggregate(result)


def rescore(out):
    """Run the measurement code again without loading any policy or fitting."""
    out = Path(out)
    return summarize(json.loads((out/'trajectories.json').read_bytes()), out/'trajectories.npz')


def evaluate(model, norm, track, starts, out, *, commands=True, progress=None):
    """Evaluate a frozen policy with 17 native or 18 command-aware observations.

    When commands=False the schedule is stored for retrospective scoring only.
    The simulation receives the same stock actions in both evaluation modes.
    """
    starts = _panel(track, starts, commands)
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    trace = out/'trajectories.npz'
    if any(f.exists() for f in (trace, out/'trajectories.json', out/'score.json')):
        raise FileExistsError(f'Existing assessment in {out}')
    if norm.training or norm.norm_reward:
        raise ValueError('Set norm.training and norm.norm_reward to False for measurement')
    import gymnasium as gym
    import sensors
    from sample import TASK, action

    arrays, episodes = {}, []
    env = gym.make(TASK)
    with (speed.wrap(env, speed.U) if commands else env) as test:
        g = test.unwrapped
        probe = sensors.ForceProbe(g)
        g._step_mujoco_simulation = probe.step
        for index, start in enumerate(starts):
            order = index % 2
            options = {'speed_order': order} if commands else None
            obs, _ = test.reset(seed=start, options=options)
            probe.n = 0
            q, v = [g.data.qpos.copy()], [g.data.qvel.copy()]
            acts, rewards, schedule = [], [], []
            for t in range(speed.STEPS):
                cmd = speed.target(t, order)
                if obs.shape != (17 + int(commands),) or (commands and obs[-1] != cmd):
                    raise ValueError('Command and policy input disagree')
                a = action(model, norm, obs)
                obs, reward, term, trunc, info = test.step(a)
                if commands and info['command_m_s'] != cmd:
                    raise ValueError('Applied command differs from policy input')
                q.append(g.data.qpos.copy())
                v.append(g.data.qvel.copy())
                acts.append(a.copy())
                rewards.append(float(reward))
                schedule.append(cmd)
                if term or trunc:
                    break
            n = len(acts)
            z = probe.traced()
            assert (term or trunc) and len(z) == 4*n and (term or n==speed.STEPS)
            dt = n / speed.HZ
            dx = float(q[-1][0]-q[0][0])
            for prefix, values in [('p', q), ('v', v), ('a', acts), ('r', rewards), ('f', z[:,:5]),
                                   ('x', np.asarray(q)[:,0]), ('c', schedule)]:
                arr = np.asarray(values, dtype='<f8' if prefix in ('x','c') else '<f4')
                if not np.isfinite(arr).all():
                    raise ValueError('Nonfinite Walker2d telemetry')
                arrays[prefix+str(start)] = arr
            episodes.append(dict(start=start, order=order, steps=n, full=bool(trunc and not term),
                                 terminated=bool(term), truncated=bool(trunc), seconds=dt,
                                 distance=dx, speed=dx/dt, stock_return=sum(rewards),
                                 effort=float(np.mean(np.sum(np.square(acts), axis=1))),
                                 angle=float(np.mean(np.abs(np.rad2deg(np.asarray(q)[1:, 2])))),
                                 initial_hash=sha256(q[0].tobytes()+v[0].tobytes()).hexdigest()))
            if progress is not None:progress(index+1)
    with trace.open('xb') as stream:
        np.savez_compressed(stream, **arrays)
    meta = dict(track=track, starts=starts, commands=commands, episodes=episodes,
                mg_N=probe.mg, sha256=sha256(trace.read_bytes()).hexdigest())
    _write(out/'trajectories.json', meta)
    result = summarize(meta, trace)
    _write(out/'score.json', result)
    return result
