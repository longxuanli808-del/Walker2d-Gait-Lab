"""4E.21 paired toe repair from scratch on the 4E.20 development panel. CPU PPO."""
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
RUN = 'p4e21'
BLOCK = 2_000_000
TOTAL = 4 * BLOCK
JOBS = (('T1',840001), ('T1',842001))
BASE_HASH = '7c0c2ac36ca4c52bde570bb06ba4c2f131b6f059e883d4669e267185bf1fa9fa'
ARMS = {
    'T1': ('heel1', 'toe_reward.py', '5a7d898b6cdade4cfa3451529b0b035df246fb186c63baeabacff2cb38741e01'),
}
CONTROL_STATE = {
    840001: 'f1d3f208a563838a09a37b07c01e18cc0af596a5df090abb73d541f2f2007860',
    842001: 'b5684289a1b62ad4430077423facf39b4f429837a53cd54b5ee16432df284ad7',
}


def parse_job(args):
    if args == ['--check']:
        return None
    if len(args) != 2 or (args[0],int(args[1])) not in JOBS:
        raise ValueError('Expected --check or T1 with seed 840001 or 842001')
    return args[0],int(args[1])


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def control_for(seed):
    """Use only control metadata. Initialize each T1 policy from its random seed."""
    path = f'p4e20/{seed}/T0'
    folder = ROOT/'results'/path
    assert sha(folder/'state.json') == CONTROL_STATE[seed]
    ref = json.loads((folder/'state.json').read_bytes())
    cfg = json.loads((folder/'config.json').read_bytes())
    score = json.loads((folder/'score.json').read_bytes())
    assert ref['status']=='done' and ref['stage']=='T0' and ref['steps']==TOTAL
    assert ref['seed']==seed==cfg['seed']==cfg['reset_base']==ref['reset_base']
    assert cfg['reward_sha256']==BASE_HASH and cfg['reward_arm']=='cadence1'
    assert cfg['eval_starts']==list(range(1840000,1840020)) and cfg['ground_gate'] is False
    assert ref['initial']==ref['checkpoints'][0]['weights']
    assert score['checkpoint']==ref['checkpoints'][-1] and score['eligible']
    for key,digest in cfg['files'].items():
        if key not in ('job.py','vec.py'):
            assert sha(HERE/key)==digest, key
    return path,ref,cfg


def verify_inputs():
    assert ROOT == Path('.') and HERE == ROOT/'training'/RUN/'toe'
    assert Path(sys.prefix).resolve() == ROOT/'.venv'
    assert os.environ['USERNAME'].lower() == 'local_runner'
    assert sha(HERE/'base_reward.py')==BASE_HASH
    for arm, file, digest in ARMS.values():
        assert sha(HERE/file) == digest, arm


def check():
    import gymnasium
    import psutil
    import torch
    import stable_baselines3
    import base_reward, toe_reward, detector, measures, sensors, heel, evaluation
    from bilateral import TwinPolicy, PooledStats
    from sample import TASK, publish, action, preview
    from vec import make_vec

    assert evaluation.DEV == range(1840000, 1840020)
    assert len({seed+i for _,seed in JOBS for i in range(128)}) == 256
    for _,seed in JOBS:
        control_for(seed)
    for module in (detector, measures, sensors, heel, toe_reward):
        module.selftest()
    import numpy as np
    for stage,(arm,_,_) in ARMS.items():
        vec = make_vec(TASK, 16, arm)
        try:
            for group,seed in JOBS:
                if group != stage:
                    continue
                assert vec.seed(seed) == list(range(seed,seed+16))
                assert vec.reset().shape == (16,17)
                assert np.isfinite(vec.step(np.zeros((16,6), dtype='f'))[1]).all()
        finally:
            vec.close()
    print('T1 paired development panel, detectors, wrapper and reset streams passed.', flush=True)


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
    from vec import make_vec
    from evaluation import capture, DEV

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    arm, reward_file, reward_hash = ARMS[stage]
    path, ref, original = control_for(seed)
    config = dict(
        run=RUN, group=stage, task=TASK, start=now(), seed=seed, reward_arm=arm,
        control=path, control_initial=ref['initial'], control_first_rollout=ref['first_rollout'], baseline_hash=BASE_HASH,
        reward_file=reward_file, reward_sha256=reward_hash, split='development', development=list(DEV),
        ground_gate=False, reset_base=seed, eval_starts=list(DEV),
        cpu=True, workers=4, envs=128, steps=TOTAL, rollout=50, last_of_each_2M=25,
        epochs=10, batch_size=256, lr=.0003, target_kl=None,
        policy='TwinPolicy', feature_stats='pooled', mlp=[64,64],
        gamma=.99, gae_lambda=.95, norm_obs=True, norm_rew=True, device='cpu',
        restart_at=BLOCK, save=list(range(0, TOTAL+1, BLOCK)),
        files={x.name: sha(x) for x in HERE.iterdir() if x.suffix in ('.py', '.json')},
        lock=sha(ROOT/'requirements-lock.txt'),
        versions={m.__name__: m.__version__ for m in (torch,mujoco,np,gymnasium,stable_baselines3)})
    for k, value in original.items():
        if k not in ('run','group','start','reward_arm','reward_file','reward_sha256','files'):
            assert config[k]==value, f'T0 configuration mismatch in {k}'
    state['reset_base'] = seed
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
        signal = preview(model, wrapper, step, out, 'reference', seed=407500)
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
        physics = make_vec(TASK, 128, arm)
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
                    digest = hashlib.sha256(b''.join(getattr(rb, k).tobytes() for k in
                        ('observations','actions','rewards','episode_starts','values','returns','advantages')))
                    state['restart_rollout' if begin else 'first_rollout'] = digest.hexdigest()
                    if begin == 0:
                        # T1 uses the identical reward on the first 50 steps.
                        state['control_rollout_matched'] = digest.hexdigest() == ref['first_rollout']
                        assert state['control_rollout_matched'], 'The first rollout differs from T0'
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
                assert state['initial']==ref['initial'], 'Initial policy weights differ from T0'
                snapshot(net, wrapper, 0)
            else:
                # Restart this fit from its own 2M snapshot but carry policy, Adam, counters and normalization.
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
            reset_base = original['reset_base']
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
    timeline = []
    for cp in state['checkpoints']:
        n = cp['steps']
        if n == 0:
            continue
        path = ck / f'step-{n}'
        for ext, key in (('.zip','model'), ('.pkl','norm')):
            assert sha(path.with_suffix(ext)) == cp[key]
        net = PPO.load(str(path.with_suffix('.zip')), device='cpu')
        verify_model(net,n)
        assert weights(net) == cp['weights']
        norm = VecNormalize.load(str(path.with_suffix('.pkl')), DummyVecEnv([lambda: gymnasium.make(TASK)]))
        try:
            assert isinstance(norm.obs_rms,PooledStats) and norm.norm_obs
            norm.training = norm.norm_reward = False
            dev_dir = out if n == TOTAL else out / f'dev-{n}'
            if n != TOTAL:
                dev_dir.mkdir()
            dev = capture(net, norm, stage, seed, cp, dev_dir, DEV)
            timeline.append({k:dev[k] for k in ('steps','walking','symptom_n','unscored','eligible','full','rate')})
            publish(out/'timeline.json',timeline)
            if n == TOTAL:
                result = dev
                result['timeline'] = timeline
                publish(out/'score.json',result)
        finally:
            norm.close()
        save_state(evaluated=n)
    publish(out/'summary.json', dict(steps=TOTAL, stage=stage, seed=seed, iterations=state['iterations'],
            reloaded=True, adam_steps=state['adam_steps'], completed=now(), trace_sha256=result['trace_sha256']))
    save_state(status='done', walking=result['walking'], strict_walks=result['strict_walks'],
               symptom_n=result['symptom_n'], unloaded=result['unloaded'])


def main():
    verify_inputs()
    os.chdir(ROOT)
    request = parse_job(sys.argv[1:])
    if request is None:
        return check()
    stage, seed = request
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
