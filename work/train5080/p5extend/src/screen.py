"""Measure a checkpoint in its own process without disturbing the trainer."""
import hashlib
import json
import os
from pathlib import Path
import sys
for env in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[env]='1'
sys.path.insert(0,str(Path(__file__).resolve().parent))

import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from manage import HERE, OUT, CK, COUNTS, SEEDS, read, safe, sha, now, plan, starts, verify_manifest
from initialize import CommandNormalize, adam_count
from sample import TASK, publish
from evaluate5 import evaluate, rescore
import speed_task


def weights(net):
    return hashlib.sha256(b''.join(p.detach().cpu().numpy().tobytes() for p in net.policy.parameters())).hexdigest()


def stats(norm):
    return hashlib.sha256(b''.join(np.asarray(getattr(r,k)).tobytes()
         for r in (norm.obs_rms,norm.ret_rms) for k in ('mean','var','count'))).hexdigest()


def score(key, step):
    manifest=verify_manifest()
    job=plan()[key]
    t=job['track']
    lock=read(OUT/'lock.json')
    assert lock['manifest']==manifest and key in lock['order']
    assert step in (2000000,4000000,6000000)
    path=safe(CK/key/f'step-{step}')
    folder=safe(OUT/key)
    cfg=read(folder/'config.json')
    ck=read(folder/'checkpoints.json')[-1]
    assert ck['steps']==step and sha(path.with_suffix('.zip'))==ck['model'] and sha(path.with_suffix('.pkl'))==ck['norm']
    assert cfg['eval_starts']==starts(t) and cfg['manifest']==manifest
    gain=2. if key=='Toe-Variant' else 1.
    assert cfg['command_gain']==1. and cfg['eval_command_gain']==gain
    dest=safe(folder/f'eval-{step}') if step!=job['total'] else folder
    net=PPO.load(str(path.with_suffix('.zip')),device='cpu')
    norm=VecNormalize.load(str(path.with_suffix('.pkl')),DummyVecEnv([lambda:speed_task.wrap(gym.make(TASK),speed_task.U)]))
    try:
        assert net.seed==SEEDS[t] and net.num_timesteps==step
        assert weights(net)==ck['weights'] and isinstance(norm,CommandNormalize) and norm.command_gain==1.
        age=adam_count(net)
        assert age==78130*((cfg['source']['cumulative_steps']+step)//2000000)
        norm.training=norm.norm_reward=False
        reference=stats(norm)
        x=np.zeros((3,18))
        x[:,17]=[1.10,1.30,1.50]
        before=norm.normalize_obs(x)
        norm.command_gain=gain
        after=norm.normalize_obs(x)
        if gain==2.:
            before[:,17]+=before[:,17]-before[1,17]
        assert np.array_equal(before,after)
        result=evaluate(net,norm,t,starts(t),dest,commands=True)
        assert read(dest/'score.json')==json.loads(json.dumps(rescore(dest)))
        assert stats(norm)==reference and weights(net)==ck['weights'] and adam_count(net)==age
        neutral=hashlib.sha256()
        with np.load(dest/'trajectories.npz',allow_pickle=False) as tr:
            for start in starts(t):
                for prefix in ('a','c','x'):
                    neutral.update(tr[prefix+str(start)][:250].tobytes())
        metrics={f:result[f] for f in (*COUNTS,'unloaded','mae_m_s','response_m_s','full','strict_walks')}
        publish(dest/'summary.json',dict(steps=step,track=t,seed=SEEDS[t],stage=job['stage'],
            completed=now(),trace_sha256=result['trace_sha256'],independently_rescored=True,
            command_gain=1.,eval_command_gain=gain,norm_stats_sha256=reference,
            neutral_sha256=neutral.hexdigest(),checkpoint=ck,**metrics))
        print(key,step,metrics,flush=True)
    finally:
        norm.close()


if __name__=='__main__':
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_grad_enabled(False)
    score(sys.argv[1],int(sys.argv[2]))
