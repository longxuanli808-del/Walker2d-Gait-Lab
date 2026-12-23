"""One continuous 6M continuation with isolated, read-only evaluations at 2M intervals."""
import hashlib
import json
import os
import sys
import subprocess
import time
import traceback
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

for var in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[var] = '1'

HERE = Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))

from manage import SEEDS,BUDGETS,plan,verify_manifest,COUNTS
RUN='p5extend'
BLOCK=2_000_000
SAVES={0,BLOCK,2*BLOCK,3*BLOCK}

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def common_rollout(buffer):
    fields = ('observations', 'actions', 'episode_starts', 'values')
    return hashlib.sha256(b''.join(getattr(buffer, name).tobytes() for name in fields)).hexdigest()


def run(stage, seed, out, ck, state, save_state):
    import gymnasium
    import mujoco
    import numpy as np
    import psutil
    import stable_baselines3
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback

    from command_net import TwinPolicy
    from sample import TASK,publish
    from initialize import init,START,adam_count,CommandNormalize
    from vec import make_vec,reset_base as reset_block,settings
    import speed_task
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    track=state['track']
    TOTAL=BUDGETS[track]
    lr=.000075
    arm=track,stage
    key=state['group']
    assert key==f'{track}-{stage}' and seed==SEEDS[track] and TOTAL==3*BLOCK
    cfg=settings(*arm)
    assert cfg['command_gain']==1.
    multiplier=cfg['tracking_multiplier']
    source=START[key]
    initial_adam=78130*(source['cumulative_steps']//BLOCK)
    state.update(adam_steps=initial_adam,initial_adam=initial_adam,command_steps=0,changed_target_steps=0,
                 slow_windows=0,slow_penalty_steps=0,slow_penalty_sum=0.,
                 fast_windows=0,fast_penalty_steps=0,fast_penalty_sum=0., **cfg)
    first={'Rapid':62_010_000, 'Toe':62_020_000}[track]
    STARTS=list(range(first,first+20))
    config=dict(run=RUN,track=track,stage=stage,task=TASK,start=now(),seed=seed,
        source=source,lr=lr,reset_base=reset_block(seed),eval_starts=STARTS,edit=dict(speed_weight=1.,motion_weight=0.),
        target_ramp_steps=0, **cfg, support_at_full_strength=False, cpu=True,workers=4,envs=128,steps=TOTAL,
        epochs=10,batch_size=256,rollout=50,last_of_each_2M=25,gamma=.99,gae_lambda=.95,
        restart_at=None, save_steps=sorted(SAVES), manifest=sha(HERE/'manifest.json'),
        **dict(lock=sha(ROOT/'requirements-lock.txt'),
              versions={m.__name__:m.__version__ for m in (torch,mujoco,np,gymnasium,stable_baselines3)}))
    state['reset_base'] = config['reset_base']
    publish(out/'config.json', config)
    start = time.monotonic()

    def weights(model):
        return hashlib.sha256(b''.join(x.detach().cpu().numpy().tobytes()
                                       for x in model.policy.parameters())).hexdigest()

    def verify_model(model, step):
        assert isinstance(model.policy, TwinPolicy)
        assert step in SAVES
        iterations=313*(step//BLOCK)
        assert model.num_timesteps == step and model._n_updates == 10*iterations
        assert model.n_steps == 50 and model.batch_size == 256 and model.n_epochs == 10
        assert model.target_kl is None and model.lr_schedule(1.) == lr
        assert all(torch.isfinite(x).all() for x in model.policy.parameters())
        assert adam_count(model) == initial_adam + 78130*(step//BLOCK)

    def snapshot(model, wrapper, step):
        path = ck/f'step-{step}'
        verify_model(model, step)
        assert isinstance(wrapper,CommandNormalize) and wrapper.command_gain == cfg['command_gain']
        model.save(str(path)+'.zip')
        wrapper.save(str(path)+'.pkl')
        state['checkpoints'].append(dict(steps=step, model=sha(path.with_suffix('.zip')),
                                         norm=sha(path.with_suffix('.pkl')), weights=weights(model)))
        publish(out/'checkpoints.json', state['checkpoints'])

    def screen(step):
        # The read-only evaluator loads the just-saved snapshot in a separate
        # process. Neither its reset seeds nor its gains touch the fit.
        assert step == state['steps'] and step in SAVES and step > 0
        assert [v['steps'] for v in state['evaluations']] == list(range(BLOCK,step,BLOCK))
        save_state(status='evaluating')
        subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-u',
                        str(HERE/'screen.py'), key, str(step)], cwd=ROOT, check=True)
        directory = out if step == TOTAL else out/f'eval-{step}'
        summary = json.loads((directory/'summary.json').read_bytes())
        assert summary['steps']==step and summary['track']==track and summary['stage']==stage
        assert summary['seed']==seed and summary['independently_rescored']
        assert summary['checkpoint']==state['checkpoints'][-1]
        state['evaluations'].append({k:summary[k] for k in (
            'steps','walking','maintained','tracking','joint','mae_m_s','response_m_s')})
        if step == TOTAL:
            report = {k:summary[k] for k in (*COUNTS,'unloaded','mae_m_s','response_m_s','full','strict_walks')}
            save_state(status='done', **report)
        else:
            save_state(status='running')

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
                for info in self.locals['infos']:
                    cmd=info['command_m_s']
                    goal=info['tracking_target_m_s']
                    assert goal == cmd and info['tracking_multiplier'] == multiplier
                    mean=info['window_mean_m_s']
                    penalty=info['speed_penalty']
                    if mean is None:
                        assert penalty == 0.
                    else:
                        assert cmd in (speed_task.SLOW_COMMAND, speed_task.FAST_COMMAND)
                        slow = cmd == speed_task.SLOW_COMMAND
                        delta = mean-1.10 if slow else 1.50-mean
                        assert penalty == cfg['speed_penalty_weight'] * max(0.,delta)
                        prefix = 'slow' if slow else 'fast'
                        state[prefix+'_windows'] += 1
                        state[prefix+'_penalty_steps'] += int(penalty > 0.)
                        state[prefix+'_penalty_sum'] += penalty
                    state['command_steps'] += int(cmd != 1.3)
                    state['changed_target_steps'] += int(goal != 1.3)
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
                        # Only Toe starts from identical policies. The two Rapid
                        # endpoints already differ before this extension.
                        assert rb.full and rb.buffer_size == 50 and rb.n_envs == 128
                        assert state['command_steps'] == state['slow_windows'] == state['fast_windows'] == 0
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
                    support_scale=0., last_step_support_scale=0.,
                    target_fraction=1., **cfg, slow_windows=state['slow_windows'],
                    slow_penalty_steps=state['slow_penalty_steps'],slow_penalty_sum=state['slow_penalty_sum'],
                    fast_windows=state['fast_windows'],
                    fast_penalty_steps=state['fast_penalty_steps'],fast_penalty_sum=state['fast_penalty_sum'],
                    command_steps=state['command_steps'],changed_target_steps=state['changed_target_steps'],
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
                if step in SAVES:
                    assert physics.get_attr('collected') == [step]*128, 'Ramp counter drift'
                    snapshot(self, wrapper, step)
                    if step < TOTAL:
                        screen(step)
                if step in SAVES or time.monotonic()-last >= 2.:
                    save_state()
                    print(f'{now()} {stage} {seed} {step:,}/{TOTAL:,} {row["fps"]:,.0f} steps/s', flush=True)
                    last = time.monotonic()

        try:
            assert begin == 0 and end==TOTAL==3*BLOCK
            net,wrapper=init(CPUWalker,physics,track,seed,lr,stage)
            state['initial'] = weights(net)
            assert state['initial']==source['weights']
            snapshot(net, wrapper, 0)
            reset_base = config['reset_base']
            assert list(physics._seeds) == list(range(reset_base, reset_base+128))
            save_state(status='running')
            net.learn(total_timesteps=end-begin, reset_num_timesteps=True, callback=Watch())
            verify_model(net, end)
            assert state['steps'] == end and state['iterations'] == 313*(end//BLOCK)
        finally:
            if wrapper is not None:
                wrapper.close()
            else:
                physics.close()


    fit(0,TOTAL)
    assert {x['steps'] for x in state['checkpoints']}==SAVES
    assert state['changed_target_steps']==state['command_steps']
    assert state['slow_windows']+state['fast_windows']<=state['command_steps']
    for mode in ('slow','fast'):
        assert 0 <= state[mode+'_penalty_steps'] <= state[mode+'_windows']
        assert (state[mode+'_penalty_sum']>0.) == (state[mode+'_penalty_steps']>0)
    screen(TOTAL)

def main():
    os.chdir(ROOT)
    digest=verify_manifest()
    if sys.argv[1:]==['--check']:
        from preflight import check
        return check()
    key,=sys.argv[1:]
    lock=json.loads((ROOT/'results'/RUN/'lock.json').read_bytes())
    assert lock['manifest']==digest and key in lock['order']
    entry=plan()[key]
    track,stage,seed,TOTAL=[entry[k] for k in ('track','stage','seed','total')]
    from sample import publish
    out,ck=[ROOT/folder/RUN/key for folder in ('results','checkpoints')]
    for d in (out, ck):
        assert not any(t.is_symlink() or t.is_junction() for t in (d, *d.parents))
        d.mkdir(parents=True, exist_ok=True)
        if any(d.iterdir()):
            raise FileExistsError(f'Existing data in {d}')
    state = dict(run=RUN, stage=stage, track=track,group=key, seed=seed, status='waiting', pid=os.getpid(),
                 steps=0, total=TOTAL, iterations=0, adam_steps=0, episodes=0, falls=0, checkpoints=[], evaluations=[],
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
