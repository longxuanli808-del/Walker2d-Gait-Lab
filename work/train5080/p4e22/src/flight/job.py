"""4E.22 flight validation. Paired 4E.19 F0 and 4E.20 ramped F1 on fresh seeds."""
import hashlib
import json
import os
import sys
import time
import traceback
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

for var in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[var] = '1'

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
RUN = 'p4e22'
BLOCK = 2_000_000
TOTAL = 4 * BLOCK
SEEDS = (930101, 931101, 932101)
ARMS = {
    'F0': ('cadence1', 'base_reward.py', '7c0c2ac36ca4c52bde570bb06ba4c2f131b6f059e883d4669e267185bf1fa9fa'),
    'F1': ('flight1', 'gait_reward.py', '19270d3feaa62f6e50f1523911756d0879bef66afc3ba7788bc22ea11c8af4a0')
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def common_rollout(buffer):
    fields = ('observations', 'actions', 'episode_starts', 'values')
    return hashlib.sha256(b''.join(getattr(buffer, name).tobytes() for name in fields)).hexdigest()


def verify_inputs():
    assert ROOT == Path('.') and HERE == ROOT/'training'/RUN/'flight'
    assert Path(sys.prefix).resolve() == ROOT/'.venv'
    assert os.environ['USERNAME'].lower() == 'local_runner'
    for arm, file, digest in ARMS.values():
        assert sha(HERE/file) == digest, arm


def check():
    import gymnasium
    import psutil
    import torch
    import stable_baselines3
    import base_reward, gait_reward, detector, measures, sensors, heel, evaluation
    from bilateral import TwinPolicy, PooledStats
    from sample import TASK, publish, action, preview
    from vec import make_vec
    from vec import reset_base

    assert list(evaluation.STARTS) == list(range(2930000, 2930020))
    assert [reset_base(s) for s in SEEDS] == list(SEEDS)
    assert len({reset_base(s)+i for s in SEEDS for i in range(128)}) == 384
    for module in (detector, measures, sensors, heel):
        module.selftest()
    assert BLOCK == gait_reward.RAMP_STEPS
    assert [gait_reward.support_scale(t) for t in (0, BLOCK//2, BLOCK, TOTAL)] == [0., .5, 1., 1.]
    # Hold the action and initial pose fixed as the support penalty changes.
    def make(t):
        return gait_reward.Walk(gymnasium.make(TASK), 'flight1', collected=t, n_envs=128)
    with base_reward.Walk(gymnasium.make(TASK), 'cadence1') as control, make(0) as a, make(999936) as b, make(BLOCK) as c:
        for seed in SEEDS:
            for first in (reset_base(seed), reset_base(seed) + 127):
                counts = [e.collected for e in (a,b,c)]
                assert len({e.reset(seed=first)[0].tobytes() for e in (control,a,b,c)}) == 1
                assert counts == [e.collected for e in (a,b,c)]
                action0 = a.action_space.low * 0.
                steps = [e.step(action0) for e in (a,b,c)]
                original = control.step(action0)
                assert all(s[0].tobytes()==original[0].tobytes() and s[2:4]==original[2:4] for s in steps)
                assert [e.collected for e in (a,b,c)] == [n+128 for n in counts]
                # No charge with support, otherwise exactly .50 times the ramp.
                for penalty in (0., .5):
                    base = [s[1]+penalty*gait_reward.support_scale(n) for s,n in zip(steps,counts)]
                    if max(abs(v-original[1]) for v in base) < 1e-10:
                        break
                else:
                    raise AssertionError('Unexpected support cost')
    # Exercise both worker branches and the post-restart count without any training.
    import numpy as np
    for stage,(arm,_,_) in ARMS.items():
        vec = make_vec(TASK, 16, arm, collected=BLOCK)
        try:
            assert vec.seed(SEEDS[0])==list(range(SEEDS[0], SEEDS[0]+16))
            first = vec.reset()
            obs, rewards, dones, _ = vec.step(np.zeros((16,6),dtype=np.float32))
            assert np.isfinite(rewards).all()
            if stage=='F0':
                reference = first, obs, dones
            else:
                assert all(np.array_equal(x,y) for x,y in zip(reference,(first,obs,dones)))
                assert vec.get_attr('collected')==[BLOCK+16]*16
        finally:
            vec.close()
    print('Flight F0 and F1 reward hashes, physics, ramp, vector resets and gait fixtures passed.', flush=True)


def run(stage, seed, out, ck, state, save_state):
    import gymnasium
    import mujoco
    import numpy as np
    import psutil
    import stable_baselines3
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
    from bilateral import TwinPolicy, PooledStats
    from sample import TASK, preview, publish
    from vec import make_vec, reset_base as reset_block
    from evaluation import capture, STARTS
    from gait_reward import RAMP_STEPS, support_scale

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    arm, reward_file, reward_hash = ARMS[stage]
    assert BLOCK == RAMP_STEPS
    ramped = stage == 'F1'
    config = dict(
        run=RUN, group=stage, task=TASK, start=now(), seed=seed, reward_arm=arm,
        reward_file=reward_file, reward_sha256=reward_hash, split='validation',
        ramp_steps=RAMP_STEPS if ramped else 0,
        ramp='linear, before each 128-transition vector step' if ramped else 'none',
        reset_base=reset_block(seed), eval_starts=list(STARTS),
        cpu=True, workers=4, envs=128, steps=TOTAL, rollout=50, last_of_each_2M=25,
        epochs=10, batch_size=256, lr=.0003, target_kl=None,
        policy='TwinPolicy', feature_stats='pooled', mlp=[64,64],
        gamma=.99, gae_lambda=.95, norm_obs=True, norm_rew=True, device='cpu',
        restart_at=BLOCK, save=list(range(0, TOTAL+1, BLOCK)),
        files={x.name: sha(x) for x in HERE.iterdir() if x.suffix in ('.py', '.json')},
        lock=sha(ROOT/'requirements-lock.txt'),
        versions={m.__name__: m.__version__ for m in (torch,mujoco,np,gymnasium,stable_baselines3)})
    state['reset_base'] = config['reset_base']
    publish(out/'config.json', config)
    start = time.monotonic()
    previews = []

    def weights(model):
        return hashlib.sha256(b''.join(x.detach().cpu().numpy().tobytes()
                                       for x in model.policy.parameters())).hexdigest()

    def verify_model(model, step):
        assert isinstance(model.policy, TwinPolicy)
        assert model.num_timesteps == step and model._n_updates == 3130*(step//BLOCK)
        assert model.n_steps == 50 and model.batch_size == 256 and model.n_epochs == 10
        assert model.target_kl is None and model.lr_schedule(1.) == .0003
        assert all(torch.isfinite(x).all() for x in model.policy.parameters())
        if step:
            assert {int(x['step'].item()) for x in model.policy.optimizer.state.values()} == {78130*(step//BLOCK)}

    def snapshot(model, wrapper, step):
        path = ck/f'step-{step}'
        verify_model(model, step)
        model.save(str(path)+'.zip')
        wrapper.save(str(path)+'.pkl')
        state['checkpoints'].append(dict(steps=step, model=sha(path.with_suffix('.zip')),
                                         norm=sha(path.with_suffix('.pkl')), weights=weights(model)))
        publish(out/'checkpoints.json', state['checkpoints'])
        signal = preview(model, wrapper, step, out, 'flight', seed=406000)
        signal.update({k:state.get(k) for k in ('steps','length','iterations','reward','entropy',
                                               'std','kl','loss','policy_loss','value_loss','clip_fraction')})
        previews.append(signal)
        publish(out/'previews.json', previews)

    def verified_files(step):
        path = ck/f'step-{step}'
        item = state['checkpoints'][-1]
        model, norm = path.with_suffix('.zip'), path.with_suffix('.pkl')
        assert step == item['steps'] and sha(model) == item['model'] and sha(norm) == item['norm']
        return str(model), str(norm)

    def fit(begin, end):
        rewards = []
        episodes = deque(maxlen=100)
        lengths = np.zeros(128, np.int32)
        last = 0.
        physics = make_vec(TASK, 128, arm, collected=begin)
        wrapper = None

        class Watch(BaseCallback):
            def _on_step(self):
                rewards.append(float(wrapper.get_original_reward().mean()))
                lengths[:] += 1
                for i in np.flatnonzero(self.locals['dones']):
                    state['episodes'] += 1
                    state['falls'] += int(not self.locals['infos'][i]['TimeLimit.truncated'])
                    episodes.append(int(lengths[i]))
                    lengths[i] = 0
                return True

        class CPUWalker(PPO):
            def collect_rollouts(self, env, callback, rollout_buffer, n_rollout_steps):
                boundary = min(end, (self.num_timesteps//BLOCK+1)*BLOCK)
                n = min((boundary-self.num_timesteps)//128, n_rollout_steps)
                assert n in (25, 50)
                rollout_buffer.buffer_size = n
                return super().collect_rollouts(env, callback, rollout_buffer, n)

            def train(self):
                nonlocal last
                step = self.num_timesteps
                if step == begin+6400:
                    rb = self.rollout_buffer
                    if begin == 0:
                        # Paired trajectories precede any PPO updates. Exclude reward-dependent fields.
                        assert rb.full and rb.buffer_size == 50 and rb.n_envs == 128
                        state['common_rollout'] = common_rollout(rb)
                    digest = hashlib.sha256(b''.join(getattr(rb, k).tobytes() for k in
                        ('observations','actions','rewards','episode_starts','values','returns','advantages')))
                    state['restart_rollout' if begin else 'first_rollout'] = digest.hexdigest()
                super().train()
                mem = psutil.virtual_memory()
                if mem.available < 1400*2**20:
                    raise MemoryError('Available memory below 1.4 GiB')
                elapsed = time.monotonic()-start
                adam = int(next(iter(self.policy.optimizer.state.values()))['step'].item())
                used = adam-state['adam_steps']
                expected = 10*((step-state['steps']+255)//256)
                assert used == expected and step-state['steps'] in (3200, 6400)
                def metric(k):
                    x = self.logger.name_to_value.get('train/'+k)
                    return float(x) if x is not None and np.isfinite(x) else None
                entropy_loss = metric('entropy_loss')
                row = dict(steps=step, iterations=state['iterations']+1, elapsed=round(elapsed, 2),
                    support_scale=support_scale(step) if ramped else 0.,
                    last_step_support_scale=support_scale(step-128) if ramped else 0.,
                    fps=round(step/max(.001, elapsed), 1), availableGiB=round(mem.available/2**30, 2),
                    cpu=psutil.cpu_percent(), ram=mem.percent, episodes=state['episodes'], falls=state['falls'],
                    length=round(float(np.mean(episodes)), 3) if episodes else None,
                    reward=float(np.mean(rewards)), kl=metric('approx_kl'), loss=metric('loss'),
                    entropy=-entropy_loss if entropy_loss is not None else None, std=metric('std'),
                    value_loss=metric('value_loss'), policy_loss=metric('policy_gradient_loss'),
                    clip_fraction=metric('clip_fraction'), adam_steps=adam, used_minibatches=used,
                    planned_minibatches=expected, short_update=False, epochs_entered=self._n_updates)
                rewards.clear()
                state.update(row)
                with (out/'metrics.jsonl').open('a', encoding='utf8') as f:
                    print(json.dumps(row, allow_nan=False), file=f)
                if step % BLOCK == 0:
                    if ramped:
                        assert physics.get_attr('collected') == [step]*128, 'Ramp counter drift'
                    snapshot(self, wrapper, step)
                if step % BLOCK == 0 or time.monotonic()-last >= 2.:
                    save_state()
                    print(f'{now()} {stage} {seed} {step:,}/{TOTAL:,} {row["fps"]:,.0f} steps/s', flush=True)
                    last = time.monotonic()

        try:
            if begin == 0:
                wrapper = VecNormalize(physics, norm_obs=True, norm_reward=True,
                                       clip_obs=10., clip_reward=10., gamma=.99)
                wrapper.obs_rms = PooledStats(shape=(17,))
                net = CPUWalker(TwinPolicy, wrapper, device='cpu', n_steps=50, batch_size=256,
                                n_epochs=10, learning_rate=.0003, target_kl=None, seed=seed, verbose=0,
                                policy_kwargs=dict(net_arch=dict(pi=[64,64], vf=[64,64])))
                state['initial'] = weights(net)
                snapshot(net, wrapper, 0)
            else:
                # 4E.13/14 restart episodes and RNG but carry policy, Adam, counters and normalization.
                assert begin == BLOCK
                model_path, norm_path = verified_files(begin)
                wrapper = VecNormalize.load(norm_path, physics)
                assert isinstance(wrapper.obs_rms, PooledStats) and wrapper.norm_reward and wrapper.norm_obs
                wrapper.training = True
                net = CPUWalker.load(model_path, env=wrapper, device='cpu', force_reset=True, seed=seed)
                verify_model(net, begin)
                assert weights(net) == state['checkpoints'][-1]['weights']
                net.set_random_seed(seed)
                state['restart_weights'] = weights(net)
            reset_base = config['reset_base']
            assert list(physics._seeds) == list(range(reset_base, reset_base+128))
            save_state(status='running')
            net.learn(total_timesteps=end-begin, reset_num_timesteps=(begin == 0), callback=Watch())
            verify_model(net, end)
            assert state['steps'] == end and state['iterations'] == 313*(end//BLOCK)
        finally:
            if wrapper is not None:
                wrapper.close()
            else:
                physics.close()

    fit(0, BLOCK)
    save_state(status='restarting')
    fit(BLOCK, TOTAL)
    save_state(status='evaluating')
    model_path, norm_path = verified_files(TOTAL)
    net = PPO.load(model_path, device='cpu')
    verify_model(net, TOTAL)
    assert weights(net) == state['checkpoints'][-1]['weights']
    norm = VecNormalize.load(norm_path, DummyVecEnv([lambda: gymnasium.make(TASK)]))
    try:
        assert isinstance(norm.obs_rms, PooledStats) and norm.norm_obs
        norm.training = False
        norm.norm_reward = False
        result = capture(net, norm, stage, seed, state['checkpoints'][-1], out)
    finally:
        norm.close()
    publish(out/'summary.json', dict(steps=TOTAL, stage=stage, seed=seed, iterations=state['iterations'],
            reloaded=True, adam_steps=state['adam_steps'], completed=now(), trace_sha256=result['trace_sha256'],
            initial=state['initial'], common_rollout=state['common_rollout'], first_rollout=state['first_rollout'],
            reset_base=config['reset_base'], restart_weights=state['restart_weights']))
    save_state(status='done', walking=result['walking'], strict_walks=result['strict_walks'],
               symptom_n=result['symptom_n'], unloaded=result['unloaded'])


def main():
    verify_inputs()
    os.chdir(ROOT)
    if sys.argv[1:] == ['--check']:
        return check()
    stage, raw_seed = sys.argv[1:]
    seed = int(raw_seed)
    assert stage in ARMS and seed in SEEDS
    from sample import publish
    out, ck = [ROOT/folder/RUN/str(seed)/stage for folder in ('results','checkpoints')]
    for d in (out, ck):
        assert not any(t.is_symlink() or t.is_junction() for t in (d, *d.parents))
        d.mkdir(parents=True, exist_ok=True)
        if any(d.iterdir()):
            raise FileExistsError(f'Existing data in {d}')
    state = dict(run=RUN, stage=stage, group=stage, seed=seed, status='waiting', pid=os.getpid(),
                 steps=0, total=TOTAL, iterations=0, adam_steps=0, episodes=0, falls=0, checkpoints=[],
                 fps=0, reward=None, kl=None, loss=None, length=None)

    def save_state(**kwargs):
        state.update(kwargs, updated=now())
        publish(out/'state.json', state)
    save_state()
    try:
        run(stage, seed, out, ck, state, save_state)
    except BaseException as err:
        traceback.print_exc()
        save_state(status='failed', error=f'{type(err).__name__} {err}'[:500])
        raise


if __name__ == '__main__':
    main()
