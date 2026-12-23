"""Lift the completed, pinned repairs into the command-aware policy."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
import torch

from command_net import PooledStats, TwinPolicy
from sample import TASK

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = json.loads((HERE / 'origins.json').read_bytes())
# The R3 filename counts only the continuation. Its serialized PPO includes
# the 8M source policy's updates as well as the final 4M repair updates.
START = {name: dict(REF[key], cumulative_steps=REF[key]['steps'] + offset)
         for name, key, offset in [('Rapid', 'R3', REF['source']['steps']),
                                   ('Toe', 'T1', 0), ('Flight', 'F1', 0)]}


def adam_count(model):
    """Read Adam's actual age and reject incomplete or inconsistent states."""
    optimizer = model.policy.optimizer
    params = [p for group in optimizer.param_groups for p in group['params']]
    if not params or any(p not in optimizer.state for p in params):
        raise ValueError('Missing Adam state')
    counters = {int(optimizer.state[p]['step'].item()) for p in params}
    if len(counters) != 1:
        raise ValueError('Inconsistent Adam step counts')
    return counters.pop()


def lift(t):
    if isinstance(t, torch.Tensor) and tuple(t.shape) == (64, 17):
        return torch.nn.functional.pad(t, (0, 1))
    return t


def check_outputs(old, orig, model, wrapper, states):
    """Compare both policies on the same physical states at every command."""
    x = np.repeat(np.asarray(states).reshape(-1, 17), 3, axis=0)
    y = np.column_stack((x, np.tile([1.1, 1.3, 1.5], len(x) // 3)))
    u, v = map(torch.as_tensor, (orig.normalize_obs(x), wrapper.normalize_obs(y)))
    assert torch.equal(u, v[:, :17])
    with torch.no_grad():
        a, value, _ = old.policy(u, deterministic=True)
        b, new_value, _ = model.policy(v, deterministic=True)
        torch.testing.assert_close(a, b, rtol=1e-5, atol=1e-5)
        torch.testing.assert_close(value, new_value, rtol=1e-5, atol=1e-5)
        return float((a - b).abs().max())


def init(cls, env, track, seed, lr):
    ref = START[track]
    path = ROOT / ref['path']
    for ext, label in [('.pkl', 'norm'), ('.zip', 'model')]:
        f = path.with_suffix(ext)
        assert not any(p.is_symlink() or p.is_junction() for p in (f, *f.parents))
        assert hashlib.sha256(f.read_bytes()).hexdigest() == ref[label]
    old = PPO.load(str(path.with_suffix('.zip')), device='cpu')
    cumulative = ref['cumulative_steps']
    assert old.num_timesteps == cumulative and old._n_updates == 3130 * (cumulative // 2_000_000)
    age = adam_count(old)
    assert age == 78130 * (cumulative // 2_000_000)
    orig = VecNormalize.load(str(path.with_suffix('.pkl')), DummyVecEnv([lambda: gym.make(TASK)]))
    try:
        wrapper = VecNormalize(env, norm_obs=True, norm_reward=True, clip_obs=orig.clip_obs,
                               clip_reward=orig.clip_reward, gamma=orig.gamma, epsilon=orig.epsilon)
        stats = wrapper.obs_rms = PooledStats(shape=(18,))
        stats.mean = np.append(orig.obs_rms.mean, 1.30)
        stats.var = np.append(orig.obs_rms.var, .02)
        stats.count = orig.obs_rms.count
        wrapper.ret_rms = deepcopy(orig.ret_rms)
        assert stats.count > 1 and wrapper.ret_rms.count > 1 and wrapper.gamma == .99
        model = cls(TwinPolicy, wrapper, device='cpu', n_steps=50, batch_size=256, n_epochs=10,
                    learning_rate=lr, target_kl=None, seed=seed, verbose=0,
                    policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64])))
        params = old.policy.state_dict()
        assert sum(tuple(t.shape) == (64, 17) for t in params.values()) == 2
        model.policy.load_state_dict({k: lift(v) for k, v in params.items()}, strict=True)
        assert [k for k, _ in model.policy.named_parameters()] == [k for k, _ in old.policy.named_parameters()]
        opts = deepcopy(old.policy.optimizer.state_dict())
        for slot in opts['state'].values():
            for k, v in slot.items():
                slot[k] = lift(v)
        for group in opts['param_groups']:
            group['lr'] = lr
        model.policy.optimizer.load_state_dict(opts)
        assert adam_count(model) == age
        for w, prior in zip(model.policy.parameters(), old.policy.parameters()):
            assert torch.equal(w, lift(prior))
            for name in ('exp_avg', 'exp_avg_sq'):
                moved = model.policy.optimizer.state[w][name]
                assert moved.shape == w.shape
                assert torch.equal(moved, lift(old.policy.optimizer.state[prior][name]))
        assert model.num_timesteps == model._n_updates == 0
        check_outputs(old, orig, model, wrapper, np.linspace(-.4, .4, 51).reshape(3, 17))
        model.set_random_seed(seed)
        return model, wrapper
    finally:
        orig.close()
