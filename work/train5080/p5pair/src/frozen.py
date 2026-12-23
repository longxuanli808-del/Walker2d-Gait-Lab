"""Evaluate the archived Control endpoints on fresh resets without training."""
import os,sys,traceback,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from manage import (ROOT,HERE,OUT,SEEDS,DIGESTS,COUNTS,read,sha,now,safe,verify_manifest,
                    baseline,plan,starts,frozen_source)
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
import torch,gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv,VecNormalize
from sample import TASK,publish
from initialize import CommandNormalize,adam_count
from evaluate5 import evaluate,rescore
import speed_task

def digest(net):
    return hashlib.sha256(b''.join(p.detach().cpu().numpy().tobytes() for p in net.policy.parameters())).hexdigest()

def check_or_score(key,manifest,check=False):
    job=plan()[key]
    assert job['total']==0
    t,stage=job['track'],job['stage']
    original=t+'-Control'
    previous=read(ROOT/'results/p5focus'/original/'state.json')
    src=frozen_source(t)
    base=ROOT/src['path']
    assert sha(base.with_suffix('.zip'))==src['model'] and sha(base.with_suffix('.pkl'))==src['norm']
    net=PPO.load(str(base.with_suffix('.zip')),device='cpu')
    norm=VecNormalize.load(str(base.with_suffix('.pkl')),DummyVecEnv([lambda:speed_task.wrap(gym.make(TASK),speed_task.U)]))
    try:
        assert net.seed==SEEDS[t] and net.num_timesteps==src['steps']==2000000
        assert digest(net)==src['weights'] and previous['adam_steps']==adam_count(net)
        assert isinstance(norm,CommandNormalize) and norm.command_gain==1.
        norm.training=norm.norm_reward=False
        mean=norm.obs_rms.mean.copy()
        var=norm.obs_rms.var.copy()
        gain=2. if key=='Toe-Variant' else 1.
        x=np.zeros((3,18));x[:,17]=[1.10,1.30,1.50]
        before=norm.normalize_obs(x)
        norm.command_gain=gain
        after=norm.normalize_obs(x)
        assert np.array_equal(before[:,:17],after[:,:17]) and np.array_equal(before[1],after[1])
        if gain==2.:
            before[:,17]+=before[:,17]-before[1,17]
        assert np.array_equal(before,after)
        if check:
            print(key,'frozen archive and gain validated',gain,flush=True)
            return
        folder=safe(OUT/key)
        folder.mkdir()
        cfg=dict(run='p5pair',track=t,stage=stage,seed=SEEDS[t],task=TASK,manifest=manifest,
                 source=src,command_gain=gain,training_gain=1.,frozen=True,steps=0,
                 tracking_multiplier=1. if t=='Rapid' else 1.5,speed_penalty_weight=0.,
                 eval_starts=starts(t),start=now())
        publish(folder/'config.json',cfg)
        state=dict(**cfg,group=key,iterations=0,total=0,trial_no=0,pid=os.getpid(),
                   frozen_weights=src['weights'],digest_origin='p5focus/'+original,
                   **{h:previous[h] for h in DIGESTS})
        def save(**kw):
            state.update(**kw,updated=now())
            publish(folder/'state.json',state)
        save(status='evaluating')
        try:
            result=evaluate(net,norm,t,starts(t),folder,commands=True,progress=lambda n:save(trial_no=n))
            assert read(folder/'score.json')==json.loads(json.dumps(rescore(folder)))
            assert np.array_equal(norm.obs_rms.mean,mean) and np.array_equal(norm.obs_rms.var,var)
            assert digest(net)==src['weights'] and previous['adam_steps']==adam_count(net)
            if key=='Toe-Variant':
                with np.load(OUT/'Toe-Control/trajectories.npz',allow_pickle=False) as left, np.load(folder/'trajectories.npz',allow_pickle=False) as right:
                    for start in starts(t):
                        for f in ('a','c','x'):
                            k=f+str(start)
                            assert np.array_equal(left[k][:250],right[k][:250])
                state['matching_prefixes']=20
            metrics={k:result[k] for k in (*COUNTS,'unloaded','mae_m_s','response_m_s','full','strict_walks')}
            publish(folder/'summary.json',dict(steps=0,track=t,seed=SEEDS[t],stage=stage,
                completed=now(),trace_sha256=result['trace_sha256'],independently_rescored=True,
                frozen=True,checkpoint=src,**metrics))
            save(status='done',**metrics)
        except Exception:
            save(status='failed',error=traceback.format_exc())
            raise
    finally:
        norm.close()

if __name__=='__main__':
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    torch.set_grad_enabled(False)
    manifest=verify_manifest()
    if sys.argv[1:]==['--check']:
        assert all(baseline()[0].values())
        for k,j in plan().items():
            if not j['total']:check_or_score(k,manifest,check=True)
    else:
        key,=sys.argv[1:]
        lock=read(OUT/'lock.json')
        assert lock['manifest']==manifest and key in lock['order']
        check_or_score(key,manifest)
