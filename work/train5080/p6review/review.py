from pathlib import Path
import os,sys,hashlib,json,time,traceback
for v in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[v]='1'
here=Path(__file__).resolve().parent
root=here.parents[1]
src=root/'training/p5extend'
sys.path.insert(0,str(src))
t=sys.argv[1]
assert t in ('Rapid','Toe') and __debug__
def h(f):
    assert f.is_relative_to(root) and not any(x.is_junction() or x.is_symlink() for x in (f,*f.parents))
    return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_bytes())
spec=read(here/'plan.json')
out=root/'results/p6review'/t
out.mkdir()
pg=dict(status='running',completed=0,total=160,trials=[])
def update(**kw):
    pg.update(kw)
    tmp=out/'tmp.json'
    tmp.write_text(json.dumps(pg,allow_nan=False))
    for n in range(30):
        try:tmp.replace(out/'progress.json');return
        except PermissionError:
            if n==29:raise
            time.sleep(.04)
update()
def run():
    assert h(src/'manifest.json')==spec['pin']
    assert all(h(src/n)==digest for n,digest in read(src/'manifest.json').items())
    from screen import weights,stats
    from initialize import adam_count,CommandNormalize
    from sample import TASK
    from evaluate5 import evaluate,rescore
    import gymnasium as gym,numpy as np,torch,speed_task
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv,VecNormalize
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_grad_enabled(False)
    gain=1.25 if t=='Rapid' else 2.
    for stage,m,fac in [(5,10,gain),(5,10,1.),(5,12,gain),(6,2,gain),(6,4,gain),(6,6,gain),(6,8,gain),(5,12,1.)]:
        name=f'P{stage}-{m}M-{int(fac*100)}'
        update(active=name)
        run,key,step=('p5extend',t+'-Variant',(m-6)*1000000) if stage==5 else ('p6speed',t,m*1000000)
        parent=root/'results'/run/key
        ref=next(x for x in read(parent/'checkpoints.json') if x['steps']==step)
        if stage==5:assert ref in spec[t]['saved']
        f=root/'checkpoints'/run/key/('step-'+str(step))
        assert h(f.with_suffix('.zip'))==ref['model'] and h(f.with_suffix('.pkl'))==ref['norm']
        oldscore=root/'results/p6check'/t/('New-'+str(int(fac*100)))/'score.json'
        assert h(oldscore)==spec[t][str(int(fac*100))]
        match=read(oldscore)
        model=PPO.load(str(f.with_suffix('.zip')),device='cpu')
        norm=VecNormalize.load(str(f.with_suffix('.pkl')),DummyVecEnv([lambda:speed_task.wrap(gym.make(TASK),speed_task.U)]))
        try:
            assert weights(model)==ref['weights'] and model.seed==spec[t]['seed']
            norm.training=norm.norm_reward=False
            assert getattr(norm,'command_gain',1.)==1.
            before=stats(norm),adam_count(model)
            class Gain:
                training=False
                norm_reward=False
                def normalize_obs(self,obs):
                    y=norm.normalize_obs(obs)
                    if fac!=1 and np.any(obs[...,17]!=1.30):
                        z=obs.copy()
                        z[...,17]=1.30
                        y[...,17]+=(fac-1)*(y[...,17]-norm.normalize_obs(z)[...,17])
                    return y
            score=evaluate(model,Gain(),t,match['starts'],out/name,commands=True)
            assert read(out/name/'score.json')==json.loads(json.dumps(rescore(out/name)))
            assert weights(model)==ref['weights'] and before==(stats(norm),adam_count(model))
            assert [(r['initial_hash'],r['order']) for r in score['rows']]==[(r['initial_hash'],r['order']) for r in match['rows']]
            row={k:score[k] for k in ['walking','tracking','joint','symptom_n','unscored','falls','mae_m_s','response_m_s']}
            row.update(arm=name,gain=fac,passed=score['joint']>=16 and 10*score['symptom_n']<=score['walking'] and not score['unscored'],early2=sum(r['steps']<250 for r in score['rows']),model=ref['model'],hash=h(out/name/'score.json'))
            pg['trials'].append(row)
            update(completed=pg['completed']+20)
            print(t,name,row['joint'],row['walking'],row['response_m_s'],flush=True)
        finally:norm.close()
    update(status='done',active=None)
try:run()
except BaseException as exc:
    traceback.print_exc()
    update(status='failed',error=repr(exc));raise
