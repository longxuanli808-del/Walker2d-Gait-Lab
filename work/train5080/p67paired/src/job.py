"""Matched Phase 6 fit with a training-only endpoint, CPU Walker2d PPO."""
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
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))

import re
import velocity
RUN='p67paired'
SEEDS={'Rapid':710002, 'Toe':840001, 'Flight':830002}
BLOCK=2_000_000

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_manifest():
    if not __debug__ or HERE!=ROOT/'training'/RUN:
        raise RuntimeError('Unexpected runtime')
    files=json.loads((HERE/'manifest.json').read_bytes())
    assert 'plan.json' in files and 'job.py' in files
    for name,digest in files.items():
        assert Path(name).name==name and sha(HERE/name)==digest,name
    assert sha(ROOT/'requirements-lock.txt')=='aebcef0ffd6b4f13b8290ac6483762e1bc6ab574c4bae8f006bf035e583894b2'


def common_rollout(buffer):
    fields = ('observations', 'actions', 'episode_starts', 'values')
    return hashlib.sha256(b''.join(getattr(buffer, name).tobytes() for name in fields)).hexdigest()


def run(stage, seed, out, ck, state, save_state, edit):
    import gymnasium
    import mujoco
    import numpy as np
    import psutil
    import stable_baselines3
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

    from command_net import TwinPolicy, PooledStats
    from sample import TASK,publish
    from initialize import init, START, adam_count
    from vec import make_vec,reset_base as reset_block
    from ramp_reward import support_scale
    import speed_task
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    track=state['track']
    TOTAL=state['total']

    assert TOTAL == (12_000_000 if track=="Rapid" else 10_000_000) and seed == SEEDS[track]
    lr=.000075
    edit=speed_task.validate(edit)
    variant=state['variant']
    arm=(track,edit['speed_weight'],edit['motion_weight'],variant)
    setting=velocity.settings(track,variant,edit)
    reference=track+'-V2'
    prior=ROOT/'results'/'p6v2'/reference
    control=json.loads((prior/'state.json').read_bytes())
    prior_edit=json.loads((prior/'config.json').read_bytes())['edit']
    assert control['seed']==seed and control['status']=='done'
    # The first 50 actions use only the neutral command. Shaping can differ from the first switch.
    assert variant == 'Paired'
    state.update(discount_sum=0.,discount_hits=0)
    parity_end=0
    state.update(extra_cost_steps=0,penalty_hits=0,activation=setting['activate_after_steps'])
    flight=track=='Flight'
    source=START[track]
    initial_adam=78130*(source['cumulative_steps']//BLOCK)
    state.update(adam_steps=initial_adam,initial_adam=initial_adam,
                 command_steps=0,changed_target_steps=0)
    config=dict(run=RUN,track=track,stage=stage,task=TASK,start=now(),seed=seed,
        source=source,lr=lr,reset_base=reset_block(seed),edit=edit,
        adjustment=setting, variant=variant, group=state['group'], training_only=True,
        parity_control='p6v2/'+reference, parity_end=parity_end, plan=sha(HERE/'plan.json'),
        target_ramp_steps=speed_task.RAMP_STEPS if edit['speed_weight'] else 0,
        support_at_full_strength=flight, cpu=True,workers=4,envs=128,steps=TOTAL,
        epochs=10,batch_size=256,rollout=50,last_of_each_2M=25,gamma=.99,gae_lambda=.95,
        restart_at=10_000_000 if track=="Rapid" else None, manifest=sha(HERE/'manifest.json'),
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
        assert model.num_timesteps == step and model._n_updates == 3130*(step//BLOCK)
        assert model.n_steps == 50 and model.batch_size == 256 and model.n_epochs == 10
        assert model.target_kl is None and model.lr_schedule(1.) == lr
        assert all(torch.isfinite(x).all() for x in model.policy.parameters())
        assert adam_count(model) == initial_adam+78130*(step//BLOCK)

    def snapshot(model, wrapper, step):
        path = ck/f'step-{step}'
        verify_model(model, step)
        model.save(str(path)+'.zip')
        wrapper.save(str(path)+'.pkl')
        # Compare weights only through the last common reward checkpoint.
        if step <= parity_end:
            ctl=prior/'checkpoints.json'
            row=next(x for x in json.loads(ctl.read_bytes()) if x['steps']==step)
            assert row['weights']==weights(model), ('Unmatched V1 checkpoint',step)
            state['matched_through']=step
        state['checkpoints'].append(dict(steps=step, model=sha(path.with_suffix('.zip')),
                                         norm=sha(path.with_suffix('.pkl')), weights=weights(model)))
        publish(out/'checkpoints.json', state['checkpoints'])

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
                active=setting['enabled'] and self.num_timesteps>setting['activate_after_steps']
                count_before=state['extra_cost_steps']
                rewards.append(float(wrapper.get_original_reward().mean()))
                for info in self.locals['infos']:
                    if 'speed_penalty' in info:
                        state['extra_cost_steps'] += 1
                        state['penalty_hits'] += int(info['speed_penalty']>0)
                    cmd = info['command_m_s']
                    cut=info.get('placement_discount',0.)
                    if cut:
                        assert track=='Rapid' and self.num_timesteps>10_000_000 and cmd==1.10
                        assert 0. < cut <= .5*info['placement_credit'] + 1.e-9
                        state['discount_sum']+=cut
                        state['discount_hits']+=1
                    goal = info['tracking_target_m_s']
                    state['command_steps'] += int(cmd != speed_task.REFERENCE)
                    state['changed_target_steps'] += int(goal != speed_task.REFERENCE)
                expected_active=0
                if active:
                    expected_active=(int(np.count_nonzero(lengths>=setting['skip_steps']))
                                     if track=='Toe' else 128)
                assert state['extra_cost_steps']-count_before==expected_active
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
                    if begin==0:
                        fields=['initial','common_rollout']
                        if edit==prior_edit:fields.append('first_rollout')
                        assert all(state[k]==control[k] for k in fields), 'First rollout mismatch'
                        state['matched_start']=True
                    else:
                        assert state['restart_verified'] and state['discount_hits']==0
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
                    support_scale=support_scale(step) if flight else 0.,
                    last_step_support_scale=support_scale(step-128) if flight else 0.,
                    target_fraction=edit['speed_weight']*min(1.,step/speed_task.RAMP_STEPS),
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
                if step % BLOCK == 0:
                    assert physics.get_attr('collected') == [step]*128, 'Ramp counter drift'
                    if not setting['enabled']:
                        assert state['extra_cost_steps']==state['penalty_hits']==0
                    elif track != 'Toe':
                        assert state['extra_cost_steps']==max(0,step-setting['activate_after_steps'])
                    if step <= 10_000_000 or not setting['enabled']:
                        assert state['discount_hits']==0
                    snapshot(self, wrapper, step)
                if step % BLOCK == 0 or time.monotonic()-last >= 2.:
                    save_state()
                    print(f'{now()} {stage} {seed} {step:,}/{TOTAL:,} {row["fps"]:,.0f} steps/s', flush=True)
                    last = time.monotonic()

        def fingerprints(net,wrapper):
            return (weights(net),hashlib.sha256(b''.join(np.asarray(getattr(r,k)).tobytes()
                for r in (wrapper.obs_rms,wrapper.ret_rms) for k in ('mean','var','count'))).hexdigest(),
                hashlib.sha256(b''.join(v.detach().cpu().numpy().tobytes()
                for slot in net.policy.optimizer.state.values() for v in slot.values())).hexdigest())
        try:
            if begin==0:
                net, wrapper = init(CPUWalker, physics, track, seed, lr)
                state['initial'],state['initial_norm'],state['initial_adam_hash']=fingerprints(net,wrapper)
                snapshot(net, wrapper, 0)
            else:
                assert track=='Rapid' and begin==10_000_000 and end==TOTAL
                model_path,norm_path=verified_files(begin)
                wrapper=VecNormalize.load(norm_path,physics)
                assert wrapper.training and wrapper.norm_obs and wrapper.norm_reward and wrapper.gamma==.99
                net=CPUWalker.load(model_path,device='cpu',env=wrapper,force_reset=True)
                assert net.seed==seed and net._last_obs is None and net.n_envs==128
                net.set_random_seed(seed)
                verify_model(net,begin)
                assert fingerprints(net,wrapper)==state['pre_restart']
                state['restart_verified']=True
            reset_base = config['reset_base']
            assert list(physics._seeds) == list(range(reset_base, reset_base+128))
            save_state(status='running')
            net.learn(total_timesteps=end-begin, reset_num_timesteps=(begin == 0), callback=Watch())
            verify_model(net, end)
            if end<TOTAL:state['pre_restart']=fingerprints(net,wrapper)
            assert state['steps'] == end and state['iterations'] == 313*(end//BLOCK)
        finally:
            if wrapper is not None:
                wrapper.close()
            else:
                physics.close()


    fit(0,10_000_000)
    if track=='Rapid':
        fit(10_000_000,TOTAL)
    assert [x['steps'] for x in state['checkpoints']] == list(range(0, TOTAL+1, BLOCK))
    save_state(status='verifying')
    model_path,norm_path=verified_files(TOTAL)
    net=PPO.load(model_path,device='cpu')
    verify_model(net,TOTAL)
    assert weights(net)==state['checkpoints'][-1]['weights']
    norm=VecNormalize.load(norm_path,DummyVecEnv([lambda:speed_task.wrap(gymnasium.make(TASK),speed_task.U)]))
    try:
        assert isinstance(norm.obs_rms,PooledStats) and norm.norm_obs
        assert np.isfinite(norm.obs_rms.var).all() and np.isfinite(norm.obs_rms.mean).all()
    finally:norm.close()
    publish(out/'summary.json',dict(steps=TOTAL,stage=stage,track=track,seed=seed,variant=variant,
        completed=now(), checkpoint=state['checkpoints'][-1], training_only=True,
        matched_through=state['matched_through'],cost_active_steps=state['extra_cost_steps'],
        penalty_hits=state['penalty_hits'],checkpoint_verified=True))
    save_state(status='done',checkpoint_verified=True)


def main():
    os.chdir(ROOT)
    verify_manifest()
    key,=sys.argv[1:]
    if not re.fullmatch(r'[A-Za-z0-9_-]+',key):
        raise ValueError('Invalid fit name')
    item=json.loads((HERE/'plan.json').read_bytes())['jobs'][key]
    track=item['track']
    seed=item['seed']
    edit=item['edit']
    TOTAL=item['total']
    variant=item['variant']
    assert seed==SEEDS[track] and TOTAL==(12_000_000 if track=="Rapid" else 10_000_000)
    velocity.settings(track,variant,edit)
    stage='Phase67-Paired'
    from sample import publish
    out,ck=[ROOT/folder/RUN/key for folder in ('results','checkpoints')]
    log_dir=ROOT/'logs'/RUN
    assert not any(t.is_symlink() or t.is_junction() for t in (log_dir,*log_dir.parents))
    log_dir.mkdir(parents=True,exist_ok=True)
    for d in (out, ck):
        assert not any(t.is_symlink() or t.is_junction() for t in (d, *d.parents))
        d.mkdir(parents=True, exist_ok=True)
        if any(d.iterdir()):
            raise FileExistsError(f'Existing data in {d}')
    state = dict(run=RUN, stage=stage, track=track,group=key, variant=variant, seed=seed, status='waiting', pid=os.getpid(),
                 steps=0, total=TOTAL, iterations=0, adam_steps=0, episodes=0, falls=0, checkpoints=[],
                 fps=0, reward=None, kl=None, loss=None, length=None)

    def save_state(**kwargs):
        state.update(kwargs, updated=now())
        publish(out/'state.json', state)
    save_state()
    try:
        run(stage, seed, out, ck, state, save_state, edit)
    except BaseException as err:
        traceback.print_exc()
        save_state(status='failed', error=f'{type(err).__name__} {err}'[:500])
        raise


if __name__ == '__main__':
    main()
