"""Restore the chosen command endpoint, including policy, Adam and normalization."""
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
from vec import settings
import speed_task

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
START = json.loads((HERE / 'resume.json').read_bytes())


class CommandNormalize(VecNormalize):
    """Persist the command transform with the statistics used at inference.

    Running statistics still consume raw observations, including the true
    command. Only the last feature passed to the actor and critic can change.
    """
    def __init__(self, venv, *, command_gain, **kwargs):
        if command_gain not in (1., 2.):
            raise ValueError('Invalid command gain')
        super().__init__(venv, **kwargs)
        self.command_gain = command_gain

    def normalize_obs(self, obs):
        y = super().normalize_obs(obs)
        if self.command_gain == 2. and self.norm_obs:
            # Use exactly the same dtype, clipping and current RMS as the
            # observation. Match the frozen gain probe, including at 1.30.
            center = obs.copy()
            center[..., 17] = speed_task.REFERENCE
            if np.any(obs[..., 17] != center[..., 17]):
                y[..., 17] += y[..., 17] - super().normalize_obs(center)[..., 17]
        return y


def adam_count(model):
    """Reject incomplete or inconsistent optimizer states."""
    optimizer = model.policy.optimizer
    params = [p for group in optimizer.param_groups for p in group['params']]
    if not params or any(p not in optimizer.state for p in params):
        raise ValueError('Missing Adam state')
    counters = {int(optimizer.state[p]['step'].item()) for p in params}
    if len(counters) != 1:
        raise ValueError('Inconsistent Adam step counts')
    return counters.pop()


def check_outputs(old, orig, model, wrapper, states):
    """Compare the restored actor/critic to the prior policy on the intended inputs."""
    x = np.atleast_2d(np.asarray(states))
    assert x.ndim == 2 and x.shape[1] in (17, 18)
    y = np.column_stack((np.repeat(x[:, :17], 3, axis=0), np.tile([1.1, 1.3, 1.5], len(x))))
    expected = orig.normalize_obs(y)
    actual = wrapper.normalize_obs(y)
    assert np.array_equal(actual[:, :17], expected[:, :17])
    assert np.array_equal(actual[1::3], expected[1::3])
    if wrapper.command_gain == 2.:
        expected[:, 17] += expected[:, 17] - np.repeat(expected[1::3, 17], 3)
    u, v = map(torch.as_tensor, (expected, actual))
    assert torch.equal(u, v)
    with torch.no_grad():
        a, value, _ = old.policy(u, deterministic=True)
        b, new_value, _ = model.policy(v, deterministic=True)
        torch.testing.assert_close(a, b, rtol=0., atol=0.)
        torch.testing.assert_close(value, new_value, rtol=0., atol=0.)
        return float((a - b).abs().max())


def init(cls, env, track, seed, lr, stage='Control'):
    cfg = settings(track, stage)
    job = f'{track}-{stage}'
    ref = START[job]
    path = ROOT / ref['path']
    assert ref['seed'] == seed and lr == .000075
    parent = {'Rapid-Variant': 'p5pair/Rapid-Variant', 'Rapid-Control': 'p5focus/Rapid-Control',
              'Toe-Control': 'p5focus/Toe-Control', 'Toe-Variant': 'p5focus/Toe-Control'}[job]
    assert path == ROOT / f'checkpoints/{parent}/step-2000000'
    assert ref['cumulative_steps'] == {'Rapid': 18_000_000, 'Toe': 14_000_000}[track]
    for ext, label in [('.pkl', 'norm'), ('.zip', 'model')]:
        f = path.with_suffix(ext)
        assert not any(p.is_symlink() or p.is_junction() for p in (f, *f.parents))
        assert hashlib.sha256(f.read_bytes()).hexdigest() == ref[label]
    old = PPO.load(str(path.with_suffix('.zip')), device='cpu')
    assert isinstance(old.policy, TwinPolicy) and old.seed == seed
    assert old.observation_space.shape == (18,) and old.lr_schedule(1.) == lr
    # PPO's local counters cover 2M. Adam includes all prior stages.
    assert old.num_timesteps == ref['steps'] == 2_000_000 and old._n_updates == 3130
    assert hashlib.sha256(b''.join(
        p.detach().cpu().numpy().tobytes() for p in old.policy.parameters()
    )).hexdigest() == ref['weights']
    age = adam_count(old)
    assert age == 78130 * (ref['cumulative_steps'] // 2_000_000)
    orig = VecNormalize.load(str(path.with_suffix('.pkl')), DummyVecEnv([
        lambda: speed_task.wrap(gym.make(TASK), speed_task.U)]))
    try:
        assert isinstance(orig, CommandNormalize) and orig.command_gain == cfg['command_gain'] == 1.
        assert isinstance(orig.obs_rms, PooledStats) and orig.obs_rms.mean.shape == (18,)
        assert orig.norm_obs and orig.norm_reward and orig.training and orig.gamma == .99
        # Keep both distributions. Clear the episodic accumulators for fresh paired resets.
        wrapper = CommandNormalize(env, command_gain=cfg['command_gain'],
                                   norm_obs=True, norm_reward=True, clip_obs=orig.clip_obs,
                                   clip_reward=orig.clip_reward, gamma=orig.gamma, epsilon=orig.epsilon)
        wrapper.obs_rms = deepcopy(orig.obs_rms)
        wrapper.ret_rms = deepcopy(orig.ret_rms)
        for label in ('obs_rms', 'ret_rms'):
            for key in ('mean', 'var', 'count'):
                x = getattr(getattr(orig, label), key)
                assert np.array_equal(x, getattr(getattr(wrapper, label), key))
        model = cls(TwinPolicy, wrapper, device='cpu', n_steps=50, batch_size=256, n_epochs=10,
                    learning_rate=lr, target_kl=None, seed=seed, verbose=0,
                    policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64])))
        model.policy.load_state_dict(old.policy.state_dict())
        assert [k for k, _ in model.policy.named_parameters()] == [k for k, _ in old.policy.named_parameters()]
        model.policy.optimizer.load_state_dict(deepcopy(old.policy.optimizer.state_dict()))
        assert adam_count(model) == age
        assert model.policy.optimizer.state_dict()['param_groups'] == old.policy.optimizer.state_dict()['param_groups']
        for w, prior in zip(model.policy.parameters(), old.policy.parameters()):
            assert torch.equal(w, prior)
            moved = model.policy.optimizer.state[w]
            source = old.policy.optimizer.state[prior]
            assert moved.keys() == source.keys()
            for name in source:
                assert torch.equal(moved[name], source[name])
            assert moved['exp_avg'].shape == moved['exp_avg_sq'].shape == w.shape
        assert model.num_timesteps == model._n_updates == 0
        check_outputs(old, orig, model, wrapper, np.linspace(-.4, .4, 51).reshape(3, 17))
        model.set_random_seed(seed)
        return model, wrapper
    finally:
        orig.close()
