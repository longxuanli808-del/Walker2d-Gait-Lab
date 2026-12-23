"""Lift a pinned native policy to the command space without changing its initial outputs."""
import hashlib,json
from pathlib import Path
import torch
import numpy as np
import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv,VecNormalize
from command_net import TwinPolicy,PooledStats
from sample import TASK
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REF=json.loads((HERE/'origins.json').read_bytes())
START={'Rapid':REF['source']}
for name,ref,model,norm in [
    ('Toe','T1','fa0fd58b8fed44a92c79c75ed145dca05bd70b9253a28178bcbf09dd60d49491','f64ec9dc50db09f8d7aaa6f8bba09cf8b8b4d531c8d8e6e78ffbefbe3df24194'),
    ('Flight','F1','297b9d72ebe2b7fed5a573f95159cbdecfeb35accdc40bff013aea3bda983db8','e1be375e1c10552baedbd9585e1088ab765f61684608959893de50b04fd9848b')]:
    START[name]=dict(steps=0,model=model,norm=norm,path=REF[ref]['path'].rsplit('/',1)[0]+'/step-0')

def lift(t):
    if isinstance(t,torch.Tensor) and tuple(t.shape)==(64,17):
        return torch.nn.functional.pad(t,(0,1))
    return t

def init(cls,env,track,seed,lr):
    ref=START[track]
    path=ROOT/ref['path']
    for ext,label in [('.pkl','norm'),('.zip','model')]:
        f=path.with_suffix(ext)
        assert not any(p.is_symlink() or p.is_junction() for p in (f,*f.parents))
        assert hashlib.sha256(f.read_bytes()).hexdigest()==ref[label]
    old=PPO.load(str(path.with_suffix('.zip')),device='cpu')
    assert old.num_timesteps==ref['steps'] and old._n_updates==3130*(ref['steps']//2_000_000)
    orig=VecNormalize.load(str(path.with_suffix('.pkl')),DummyVecEnv([lambda:gym.make(TASK)]))
    try:
        wrapper=VecNormalize(env,norm_obs=True,norm_reward=True,clip_obs=10.,clip_reward=10.,gamma=.99)
        stats=wrapper.obs_rms=PooledStats(shape=(18,))
        stats.mean=np.append(orig.obs_rms.mean,1.30 if track=='Rapid' else 0.)
        stats.var=np.append(orig.obs_rms.var,.02 if track=='Rapid' else 1.)
        stats.count=orig.obs_rms.count
        wrapper.ret_rms=orig.ret_rms
        assert (stats.count>1)==(track=='Rapid')
        model=cls(TwinPolicy,wrapper,device='cpu',n_steps=50,batch_size=256,n_epochs=10,
                  learning_rate=lr,target_kl=None,seed=seed,verbose=0,
                  policy_kwargs=dict(net_arch=dict(pi=[64,64],vf=[64,64])))
        params=old.policy.state_dict()
        assert sum(tuple(t.shape)==(64,17) for t in params.values())==2
        model.policy.load_state_dict({k:lift(v) for k,v in params.items()},strict=True)
        assert [k for k,_ in model.policy.named_parameters()]==[k for k,_ in old.policy.named_parameters()]
        opts=old.policy.optimizer.state_dict()
        for slot in opts['state'].values():
            for k,v in slot.items():slot[k]=lift(v)
        for g in opts['param_groups']:g['lr']=lr
        model.policy.optimizer.load_state_dict(opts)
        for w,s in model.policy.optimizer.state.items():
            assert s['exp_avg'].shape==s['exp_avg_sq'].shape==w.shape
        # Let the PPO counters describe the new fit only. Adam keeps its historical age.
        assert model.num_timesteps==0 and model._n_updates==0
        x=np.linspace(-.4,.4,51).reshape(3,17)
        y=np.column_stack((x,[1.1,1.3,1.5]))
        u,v=map(torch.as_tensor,(orig.normalize_obs(x),wrapper.normalize_obs(y)))
        assert torch.equal(u,v[:,:17])
        with torch.no_grad():
            for a,b in zip(old.policy(u,deterministic=True),model.policy(v,deterministic=True)):
                torch.testing.assert_close(a,b,rtol=1e-5,atol=1e-5)
        model.set_random_seed(seed)
        return model,wrapper
    finally:orig.close()
