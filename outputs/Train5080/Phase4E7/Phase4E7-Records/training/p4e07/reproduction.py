"""Compare the 2M B checkpoint to the archived 2M A. No access to live training states."""
from pathlib import Path
import io,zipfile
import numpy as np
import torch
import acquire as ac
def same(a,b):
    if type(a)!=type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,(tuple,list)):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    if isinstance(a,torch.Tensor):return a.dtype==b.dtype and torch.equal(a,b)
    if isinstance(a,np.ndarray):return np.array_equal(a,b)
    return bool(a==b)
def compare(models,episodes):
    def get(prefix):
        with zipfile.ZipFile(ac.safe(prefix.with_suffix('.zip'))) as z:
            weights=[torch.load(io.BytesIO(z.read(f)),map_location='cpu',weights_only=True) for f in ['policy.pth','policy.optimizer.pth']]
        env=ac.VecNormalize.load(str(ac.safe(prefix.with_suffix('.pkl'))),ac.DummyVecEnv([lambda:ac.gym.make(ac.TASK)]))
        try:
            stats=[(v.count,v.mean,v.var) for v in (env.obs_rms,env.ret_rms)]
            return [*weights,stats]
        finally:env.close()
    a,b=[get(p) for p in models]
    checks=dict(zip(('policy','adam','normalizer'),[same(x,y) for x,y in zip(a,b)]))
    with np.load(episodes[0],allow_pickle=False) as x,np.load(episodes[1],allow_pickle=False) as y:
        checks['trajectories']=len(x.files)==100 and set(x.files)==set(y.files) and all(same(x[k],y[k]) for k in x.files)
    return dict(matched=all(checks.values()),checks=checks)

