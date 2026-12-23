"""Synchronous SB3 vector API. Spawned children import physics only, no PyTorch."""

import multiprocessing as mp
import traceback


def _work(conn, name, width, arm):
    envs = []
    try:
        import gymnasium as gym

        if arm == "B":
            from gait_reward import Walk
        for _ in range(width):
            e = gym.make(name)
            envs.append(Walk(e) if arm == "B" else e)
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


def make_vec(name, n, arm):
    import gymnasium as gym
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
            with gym.make(name) as ref:
                obs, action = ref.observation_space, ref.action_space
            try:
                if psutil.virtual_memory().available < ((1000 + 85 * workers) * 2**20):
                    raise RuntimeError("Not enough available memory for physics processes")
                for _ in range(workers):
                    a, b = ctx.Pipe()
                    job = ctx.Process(target=_work, args=(b, name, width, arm), daemon=True)
                    job.start()
                    b.close()
                    self.pipes.append(a)
                    self.workers.append(job)
                for pipe in self.pipes:
                    if not pipe.poll(50):
                        raise TimeoutError("Physics worker startup")
                    assert self.read(pipe) is True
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
