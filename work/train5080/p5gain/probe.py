"""Fixed-policy command sensitivity on matched starts. No policy updates."""
import os, sys, hashlib, time, json, traceback
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
LOCAL=Path(__file__).resolve().parent
PILOT=LOCAL.parent/'p5extend'
sys.path.insert(0,str(PILOT))
from manage import ROOT, OUT, CK, now, read, safe, sha, starts, verify_manifest
from sample import TASK, publish
from screen import weights, stats
from initialize import CommandNormalize, adam_count
from evaluate5 import evaluate, rescore
import speed_task
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
import numpy as np
import torch
import gymnasium as gym

DEST=safe(ROOT/'results/p5gain')
SOURCE=OUT/'Rapid-Variant'
MODEL=CK/'Rapid-Variant/step-6000000'
GAINS=(100,125,150,200)
PIN='7868cb3801dd5ea0f601d16e3fcf3e1938859f459db57476b6f6bcc52cd31d39'
ARCHIVED='4047c85bf5eb068431981be94ff96a645df37f8f9ffe981b54d10635c65e31d5'


class Gain:
    training=False
    norm_reward=False

    def __init__(self,norm,factor):
        assert norm.command_gain==1. and norm.norm_obs and not norm.training and not norm.norm_reward
        self.base=norm
        self.factor=factor

    def normalize_obs(self,obs):
        # Keep all features apart from command at the original normalized values.
        result=self.base.normalize_obs(obs)
        if self.factor!=1. and np.any(obs[...,17]!=speed_task.REFERENCE):
            neutral=obs.copy()
            neutral[...,17]=speed_task.REFERENCE
            result[...,17]+=(self.factor-1.)*(result[...,17]-self.base.normalize_obs(neutral)[...,17])
        return result


def check_source():
    assert verify_manifest()==PIN and sha(SOURCE/'score.json')==ARCHIVED
    assert read(OUT/'results.json')['status']=='done'
    info=read(SOURCE/'summary.json')
    ck=read(SOURCE/'checkpoints.json')[-1]
    assert ck==info['checkpoint'] and ck['steps']==6_000_000 and info['seed']==710002
    assert info['joint']==8 and info['command_gain']==info['eval_command_gain']==1.
    assert sha(MODEL.with_suffix('.zip'))==ck['model'] and sha(MODEL.with_suffix('.pkl'))==ck['norm']
    assert sha(SOURCE/'trajectories.npz')==info['trace_sha256']
    for f,h in read(LOCAL/'manifest.json').items():
        assert sha(LOCAL/f)==h
    return info


def analyze(folder,result,prefixes):
    assert read(folder/'score.json')==json.loads(json.dumps(rescore(folder)))
    segments={}
    with np.load(folder/'trajectories.npz',allow_pickle=False) as tr:
        for r in result['rows']:
            k=str(r['start'])
            digest=hashlib.sha256()
            for col,size in (('x',251),('p',251),('a',250),('c',250)):
                digest.update(tr[col+k][:size].tobytes())
            pair=(r['initial_hash'],digest.hexdigest())
            assert prefixes.setdefault(k,pair)==pair
            if r['full']:
                x=tr['x'+k]
                commands=tr['c'+k]
                windows={'slow':[],'fast':[]}
                for t in range(250,750,25):
                    label={1.10:'slow',1.50:'fast'}[commands[t]]
                    windows[label].append(float(x[t+25]-x[t])*5)
                assert all(len(v)==10 for v in windows.values())
                assert abs(np.mean(windows['fast'])-np.mean(windows['slow'])-r['response_m_s'])<1e-10
                segments[k]=windows
    publish(folder/'windows.json',segments)


def run(status,update):
    info=check_source()
    ck=info['checkpoint']
    net=PPO.load(str(MODEL.with_suffix('.zip')),device='cpu')
    norm=VecNormalize.load(str(MODEL.with_suffix('.pkl')),DummyVecEnv([lambda:speed_task.wrap(gym.make(TASK),speed_task.U)]))
    try:
        assert net.seed==710002 and net.num_timesteps==6000000
        assert isinstance(norm,CommandNormalize) and norm.command_gain==1.
        norm.training=norm.norm_reward=False
        age=adam_count(net)
        def frozen():
            assert weights(net)==ck['weights'] and stats(norm)==info['norm_stats_sha256']
            assert adam_count(net)==age and norm.command_gain==1.
        frozen()
        panel=starts('Rapid')
        archive=read(SOURCE/'score.json')
        assert panel==list(range(62010000,62010020))==archive['starts']
        status.update(seed=net.seed,model=ck['model'],manifest=sha(LOCAL/'manifest.json'),source_manifest=PIN,adam_steps=age)
        prefixes={}
        x=np.zeros((3,18))
        x[:,17]=[1.1,1.3,1.5]
        base=norm.normalize_obs(x)
        assert base[0,17]<base[1,17]<base[2,17]
        for pct in GAINS:
            wrapper=Gain(norm,pct/100.)
            y=wrapper.normalize_obs(x)
            assert np.array_equal(y[:,:17],base[:,:17]) and np.array_equal(y[1],base[1])
            np.testing.assert_allclose(y[:,17]-base[1,17],(base[:,17]-base[1,17])*(pct/100.),atol=1e-6)
            seen={}
            for suffix,order in [('a',panel),('b',panel[::-1])]:
                key=f'g{pct}-{suffix}'
                folder=safe(DEST/key)
                assert not folder.exists()
                update('running',current=key)
                result=evaluate(net,wrapper,'Rapid',order,folder,commands=True)
                analyze(folder,result,prefixes)
                if key=='g100-a':
                    assert read(folder/'score.json')['rows']==archive['rows']
                for row in result['rows']:
                    seen.setdefault(row['start'],[]).append(row['order'])
                frozen()
                status['panels'][key]={name:result[name] for name in
                    ('walking','maintained','tracking','joint','symptom_n','falls','mae_m_s','response_m_s')}
                status['panels'][key].update(score_sha256=sha(folder/'score.json'),windows_sha256=sha(folder/'windows.json'),
                                            trajectory_sha256=result['trace_sha256'])
                status['completed']+=20
                print(key,status['panels'][key],flush=True)
                update('running')
            assert len(seen)==20 and all(sorted(orders)==[0,1] for orders in seen.values())
        assert len(prefixes)==20 and status['completed']==160
        assert check_source()==info
        status['checks']=dict(weights_frozen=True,statistics_frozen=True,optimizer_steps_unchanged=True,
            archived_rows_reproduced=True,initial_and_neutral_prefix_match=True,all_panels_rescored=True,both_orders_per_start=True)
    finally:
        norm.close()


if __name__=='__main__':
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_grad_enabled(False)
    assert not any(DEST.iterdir())
    t0=time.monotonic()
    status=dict(started=now(),completed=0,total=160,panels={},pid=os.getpid())
    def update(state,**more):
        status.update(status=state,updated=now(),elapsed_s=round(time.monotonic()-t0,2),**more)
        if state=='done':
            publish(DEST/'results.json',status)
        publish(DEST/'status.json',status)
    update('running',current='checks')
    try:
        run(status,update)
        update('done',current=None)
    except BaseException:
        update('failed',error=traceback.format_exc()[-1500:])
        raise
