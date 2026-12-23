"""Paired Phase 5 command environments using synchronous SB3 workers."""

import multiprocessing as mp
import traceback

RESET_BASE = {710002: 63_010_000, 840001: 63_020_000}


def settings(track, stage):
    """Training is identical for the two Toe jobs. Gain is applied only by screen.py."""
    if track not in ('Rapid', 'Toe') or stage not in ('Control', 'Variant'):
        raise ValueError(f'Unexpected Phase 5 arm: {(track, stage)!r}')
    return dict(tracking_multiplier=1. if track == 'Rapid' else 1.5,
                speed_penalty_weight=2. if (track, stage) == ('Rapid', 'Variant') else 0.,
                command_gain=1., eval_command_gain=2. if (track, stage) == ('Toe', 'Variant') else 1.)


def reset_base(seed):
    """Provide fresh matched A/B physics resets under the same fixed PPO seed."""
    return RESET_BASE[seed]


def _make_env(name, arm, collected, n_envs):
    import gymnasium as gym
    from speed_task import wrap

    track, stage = arm
    cfg = settings(track, stage)
    if track == "Rapid":
        from v3 import Walk

        reward = "cadence3"
    else:
        from toe_reward import Walk

        reward = "heel1"
    base = gym.make(name)
    try:
        inherited = Walk(base, reward)
        return wrap(inherited, {"speed_weight": 1., "motion_weight": 0.0},
                    multiplier=cfg['tracking_multiplier'], speed_penalty_weight=cfg['speed_penalty_weight'],
                    collected=collected, n_envs=n_envs)
    except BaseException:
        base.close()
        raise


def _work(conn, name, width, arm, collected, n_envs):
    envs = []
    try:
        for _ in range(width):
            envs.append(_make_env(name, arm, collected, n_envs))
        conn.send(True)
        while True:
            op, payload = conn.recv()
            if op == "close":
                break
            if op == "reset":
                conn.send([e.reset(seed=s, options=o) for e, (s, o) in zip(envs, payload)])
            elif op == "step":
                reply = []
                for e, a in zip(envs, payload):
                    obs, r, term, trunc, info = e.step(a)
                    info["TimeLimit.truncated"] = bool(trunc and not term)
                    reset_info = None
                    if term or trunc:
                        info["terminal_observation"] = obs
                        obs, reset_info = e.reset()
                    reply.append((obs, r, term or trunc, info, reset_info))
                conn.send(reply)
            elif op == "attr":
                conn.send([e.get_wrapper_attr(payload) for e in envs])
            else:
                raise ValueError(op)
    except (EOFError, BrokenPipeError):
        pass
    except Exception:
        conn.send(traceback.format_exc())
    finally:
        for e in envs:
            e.close()
        conn.close()


def make_vec(name, n, arm, *, collected):
    import numpy as np
    import psutil
    from stable_baselines3.common.vec_env import VecEnv

    ctx = mp.get_context("spawn")
    workers = 4
    assert n in (16, 32, 64, 128, 200) and n % workers == 0
    width = n // workers

    class GroupVec(VecEnv):
        def __init__(self):
            self.pipes = []
            self.workers = []
            with _make_env(name, arm, collected, n) as ref:
                obs, action = ref.observation_space, ref.action_space
                assert obs.shape == (18,) and action.shape == (6,)
            try:
                if psutil.virtual_memory().available < ((1000 + 85 * workers) * 2**20):
                    raise RuntimeError("Not enough available memory for physics processes")
                for _ in range(workers):
                    a, b = ctx.Pipe()
                    job = ctx.Process(
                        target=_work, args=(b, name, width, arm, collected, n), daemon=True
                    )
                    job.start()
                    b.close()
                    self.pipes.append(a)
                    self.workers.append(job)
                for pipe in self.pipes:
                    if not pipe.poll(50):
                        raise TimeoutError("Physics worker startup")
                    if self.read(pipe) is not True:
                        raise RuntimeError("Unexpected physics startup response")
                super().__init__(n, obs, action)
            except BaseException:
                self.close()
                raise

        @staticmethod
        def read(pipe):
            reply = pipe.recv()
            if isinstance(reply, str):
                raise RuntimeError(reply)
            return reply

        def gather(self):
            return [item for pipe in self.pipes for item in self.read(pipe)]

        def scatter(self, op, xs):
            for j, pipe in enumerate(self.pipes):
                pipe.send((op, xs[j * width : (j + 1) * width]))

        def seed(self, seed=None):
            # SB3 passes the PPO seed to the vector environment on initialization.
            return super().seed(reset_base(seed))

        def reset(self):
            self.scatter("reset", list(zip(self._seeds, self._options)))
            results = self.gather()
            self.reset_infos = [r[1] for r in results]
            self._reset_seeds()
            self._reset_options()
            return np.stack([r[0] for r in results])

        def step_async(self, actions):
            self.scatter("step", actions)

        def step_wait(self):
            values = self.gather()
            obs, reward, done, info, resets = zip(*values)
            for i, r in enumerate(resets):
                if r is not None:
                    self.reset_infos[i] = r
            return np.stack(obs), np.asarray(reward, np.float32), np.asarray(done, bool), list(info)

        def get_attr(self, attr_name, indices=None):
            for channel in self.pipes:
                channel.send(("attr", attr_name))
            data = self.gather()
            return [data[i] for i in self._get_indices(indices)]

        def set_attr(self, *a, **k):
            raise NotImplementedError

        def env_method(self, *a, **k):
            raise NotImplementedError

        def env_is_wrapped(self, wrapper_class, indices=None):
            # The fixed stock Gym environments never contain an SB3 Monitor.
            if wrapper_class.__name__ == "Monitor":
                return [False for _ in self._get_indices(indices)]
            raise NotImplementedError

        def close(self):
            for channel in self.pipes:
                try:
                    channel.send(("close", None))
                except (OSError, EOFError):
                    pass
                channel.close()
            for job in self.workers:
                job.join(2)
                if job.is_alive():
                    job.terminate()
                    job.join()
            self.workers.clear()
            self.pipes.clear()

    return GroupVec()
