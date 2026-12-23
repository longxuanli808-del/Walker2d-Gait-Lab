"""Matched, frozen-policy speed check. No optimizer updates or training handoff."""
import os,sys,time,json,hashlib,traceback,subprocess
from pathlib import Path
from datetime import datetime,timezone
for v in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[v]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'results/p6check'
SRC=ROOT/'training/p67confirm'
sys.path.insert(0,str(SRC))
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(f):return json.loads(f.read_bytes())
def sha(f):
    assert f.is_relative_to(ROOT) and '..' not in f.parts and not any(x.is_junction() or x.is_symlink() for x in (f,*f.parents))
    return hashlib.sha256(f.read_bytes()).hexdigest()
def publish(f,data):
    tmp=f.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,allow_nan=False,indent=2),encoding='utf8')
    for n in range(30):
        try:tmp.replace(f);return
        except PermissionError:
            if n==29:raise
            time.sleep(.03)
def verify():
    assert __debug__ and HERE==Path('./training/p6check')
    for k,val in read(HERE/'manifest.json').items():assert sha(HERE/k)==val,k
    for k,val in spec['pins'].items():assert sha(SRC/k)==val,k
    assert sha(ROOT/'training/p6speed/manifest.json')==spec['fit_pin']
    assert read(ROOT/'results/p6speed/results.json')['status']=='done'
    return sha(HERE/'manifest.json')
spec=read(HERE/'plan.json')
def run(t):
    folder=OUT/t
    folder.mkdir()
    case=spec['cases'][t]
    gains=case['gains']
    starts=case['starts']
    pg=dict(status='running',pid=os.getpid(),started=now(),completed=0,total=40*len(gains),trials=[])
    def report(**kwargs):
        pg.update(updated=now(),**kwargs)
        publish(folder/'progress.json',pg)
    report()
    try:
        pin=verify()
        import gymnasium as gym,torch,numpy as np,speed_task
        from stable_baselines3 import PPO
        from stable_baselines3.common.vec_env import DummyVecEnv,VecNormalize
        from command_net import PooledStats
        from initialize import adam_count
        from sample import TASK
        from evaluate5 import evaluate,rescore
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        torch.set_grad_enabled(False)
        ref=case['control']
        paired={}
        def weights(net):return hashlib.sha256(b''.join(p.detach().cpu().numpy().tobytes() for p in net.policy.parameters())).hexdigest()
        def stats(norm):return hashlib.sha256(b''.join(np.asarray(getattr(r,k)).tobytes() for r in (norm.obs_rms,norm.ret_rms) for k in ('mean','var','count'))).hexdigest()
        for arm,runid,key in [('New','p6speed',t),('C',ref['previous_run'],ref['key'])]:
            old=ROOT/'results'/runid/key
            base=ROOT/'checkpoints'/runid/key/'step-10000000'
            ck=read(old/'checkpoints.json')[-1]
            state=read(old/'state.json')
            cfg=read(old/'config.json')
            assert cfg['track']==t and cfg['edit']==ref['edit'] and cfg['seed']==ref['seed']
            assert state['status']=='done' and all(state[k]==ref[k] for k in ['initial','first_rollout','common_rollout'])
            assert ck['steps']==10_000_000 and sha(base.with_suffix('.zip'))==ck['model'] and sha(base.with_suffix('.pkl'))==ck['norm']
            if arm=='New':
                assert cfg['adjustment']['eval_command_gain']==gains[0] and state['checkpoint_verified']
            net=PPO.load(str(base.with_suffix('.zip')),device='cpu')
            norm=VecNormalize.load(str(base.with_suffix('.pkl')),DummyVecEnv([lambda:speed_task.wrap(gym.make(TASK),speed_task.U)]))
            try:
                assert isinstance(norm.obs_rms,PooledStats) and net.num_timesteps==ck['steps'] and net.seed==ref['seed']
                norm.training=norm.norm_reward=False
                assert weights(net)==ck['weights'] and norm.norm_obs
                frozen=stats(norm),adam_count(net)
                prefixes={}
                for gain in gains:
                    mode=arm+'-'+str(round(gain*100))
                    dest=folder/mode
                    before=pg['completed']
                    report(active=mode)
                    class Gain:
                        training=False
                        norm_reward=False
                        def normalize_obs(self,obs):
                            y=norm.normalize_obs(obs)
                            if gain!=1. and np.any(obs[...,17]!=speed_task.REFERENCE):
                                center=obs.copy()
                                center[...,17]=speed_task.REFERENCE
                                y[...,17]+=(gain-1.)*(y[...,17]-norm.normalize_obs(center)[...,17])
                            return y
                    # Observe iteration of the first validated start list to publish live counts.
                    import evaluate5
                    raw_panel=evaluate5._panel
                    class Panel(list):
                        def __iter__(self):
                            for idx,item in enumerate(super().__iter__()):
                                yield item
                                if pg['completed']<before+idx+1:report(completed=before+idx+1)
                    def panel_once(*args):
                        evaluate5._panel=raw_panel
                        return Panel(raw_panel(*args))
                    evaluate5._panel=panel_once
                    result=evaluate(net,Gain(),t,starts,dest,commands=True)
                    assert read(dest/'score.json')==json.loads(json.dumps(rescore(dest)))
                    assert weights(net)==ck['weights'] and frozen==(stats(norm),adam_count(net))
                    assert [r['start'] for r in result['rows']]==starts
                    with np.load(dest/'trajectories.npz',allow_pickle=False) as data:
                        for i,r in enumerate(result['rows']):
                            s=r['start']
                            assert r['order']==i%2 and paired.setdefault(s,r['initial_hash'])==r['initial_hash']
                            pref=hashlib.sha256(b''.join(data[a+str(s)][:250].tobytes() for a in ('a','c','x'))).hexdigest()
                            assert prefixes.setdefault(s,pref)==pref
                            assert r['joint']==bool(r['gait'] and r['symptom'] is False and r['mae_m_s']<=.15 and r['response_m_s']>=.15)
                    assert len(set(paired.values()))==20
                    w=result['walking']
                    passed=bool(w>=16 and result['unscored']==0 and 10*result['symptom_n']<=w and result['joint']>=16)
                    row={k:result[k] for k in ['walking','tracking','joint','maintained','symptom_n','unscored','falls','mae_m_s','response_m_s','trace_sha256']}
                    row.update(arm=arm,gain=gain,passed=passed,model=ck['model'],norm=ck['norm'],score_hash=sha(dest/'score.json'),primary=gain==gains[0])
                    pg['trials'].append(row)
                    print(t,mode,row['walking'],row['tracking'],row['joint'],passed,flush=True)
                    report(completed=before+20)
            finally:norm.close()
        assert verify()==pin and pg['completed']==pg['total']
        report(status='done',ended=now(),active=None,paired=True,frozen=True,rescored=True)
    except BaseException as exc:
        report(status='failed',error=f'{type(exc).__name__}: {exc}'[:250])
        raise
def main():
    pin=verify()
    if sys.argv[1:]:
        t,=sys.argv[1:]
        assert t in spec['cases']
        return run(t)
    assert not any(OUT.iterdir())
    publish(OUT/'lock.json',dict(start=now(),manifest=pin))
    workers={}
    for t in spec['cases']:
        with (ROOT/'logs/p6check'/(t+'.log')).open('xb') as f:
            workers[t]=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(HERE/'check.py'),t],stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
    codes={t:proc.wait() for t,proc in workers.items()}
    verify()
    publish(OUT/'results.json',dict(status='done' if not any(codes.values()) else 'failed',codes=codes,ended=now(),manifest=pin))
if __name__=='__main__':main()
