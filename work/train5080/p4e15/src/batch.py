"""Phase 4E.15. Restart the 6M R0 control under Plan A."""
from pathlib import Path
import os,sys,subprocess,time,traceback,json,shutil
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import acquire as ac, detector, protocol as pr,psutil,numpy as np
from sample import publish,preview
from bilateral import TwinPolicy,PooledStats
import gymnasium as gym
root=base.parents[1];run=base.name
safe,sha,now=ac.safe,ac.sha,ac.now
out=safe(root/'results'/run);logs=safe(root/'logs'/run)
ck=safe(root/'checkpoints'/run)
def read(f):return json.loads(safe(f).read_bytes())
spec=read(base/'study.json')
parent=spec['parent']
old=safe(root/'results'/parent)
keys=['flight0-37401','flight1-37401']
levels=spec['levels']
q=dict(history=[],status='testing',completed=0,maximum=8,keys=keys[:1])
lock={f.name:sha(f) for f in base.iterdir() if f.suffix in ('.py','.json')}
def check():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==root/'.venv'
    assert parent=='p4e14' and spec['seed']==37401 and levels==[6000000,6499200,6998400,7497600,8000000,8499200,8998400,9497600,10000000]
    assert spec['lr']==.0001 and spec['original_lr']==.0003 and spec['resume']==6000000
    assert sha(root/'requirements-lock.txt')==spec['requirements']
    assert read(old/'queue.json')['status']=='done'
    pr.selftest();detector.selftest();ac.sensors.selftest()
    for f,h in lock.items():
        if f not in ('batch.py','acquire.py','study.json','train.py'):
            assert h==sha(safe(root/'training'/parent/f)),f
    key=keys[0]
    cfg=old/key/'config.json'
    assert sha(safe(cfg))==spec['configs'][key]
    assert sha(safe(old/'diagnostics/s37401-flight0-6M.scores.json'))==spec['source_scores']
    data=read(cfg)
    assert data['seed']==37401 and data['steps']==10000000 and data['lock']==spec['requirements']
    assert read(old/key/'checkpoints.json')[2]==spec['checkpoints'][key]
    path=safe(root/'checkpoints'/parent/key/'step-6000000')
    for ext,c in [('.zip','model'),('.pkl','norm')]:
        assert sha(safe(path.with_suffix(ext)))==spec['checkpoints'][key][c]
    assert data['run']==parent and data['group']=='flight0' and data['files']['gait_reward.py']==lock['gait_reward.py']==spec['reward_sha']
    assert spec['reward_arm']==data['reward_arm']=='cadence1' and data['lr']==.0003 and data['envs']==128
    net=ac.PPO.load(str(path.with_suffix('.zip')),device='cpu')
    assert net.num_timesteps==6000000 and net._n_updates==9390 and isinstance(net.policy,TwinPolicy)
    assert {int(x['step'].item()) for x in net.policy.optimizer.state.values()}=={234390}
    assert net.lr_schedule(1.)==.0003 and net.target_kl is None and net.n_steps==50 and net.batch_size==256 and net.n_epochs==10
    vec=ac.VecNormalize.load(str(path.with_suffix('.pkl')),ac.DummyVecEnv([lambda:gym.make('Walker2d-v5')]))
    assert isinstance(vec.obs_rms,PooledStats) and vec.norm_obs and vec.norm_reward
    print('Verified 6M R0, original reward, normalization, Adam 234390 and PPO 9390.',flush=True)
    vec.close()
    assert psutil.virtual_memory().available>5*2**30 and shutil.disk_usage(root).free>5*2**30
def save(s):
    q.update(status=s,time=now())
    publish(out/'queue.json',q)
def note(msg):
    print(now(),msg,flush=True)
    q['history'].append(msg);save('running')
def evaluate(i,n,hold=False):
    start=spec['fresh' if hold=='fresh' else 'hold' if hold else 'dev']
    rec=ac.capture(spec['seed'],'flight'+str(i),n,range(start,start+20),hold)
    tag=rec['label'];p=ac.out/(tag+'.npz')
    rows=detector.score(rec,p)
    with np.load(p,allow_pickle=False) as z:
        for r in rows:
            a=str(r['start'])
            pr.inspect_walk(r,z['p'+a],z['f'+a],'flight')
    json.dumps(rows,allow_nan=False)
    scores=dict(label=tag,episodes=rows)
    publish(ac.out/(tag+'.scores.json'),scores)
    if not hold and n==6000000:
        assert rows==read(old/'diagnostics/s37401-flight0-6M.scores.json')['episodes'], '6M replay mismatch'
    v=pr.label(rows)
    q.setdefault('scores',{})[tag]=v
    note(f"{tag} walks {v['walking']}/20 strict {v['strict_walks']} affected {v['symptom_n']}")
def main():
    assert run=='p4e15' and not (out/'queue.json').exists()
    publish(out/'locked.json',dict(time=now(),files=lock));save('testing')
    check()
    ac.out.mkdir()
    key=keys[0]
    with (logs/(key+'.log')).open('xb') as f:
        job=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(base/'train.py'),'pilot','flight0','37401'],cwd=root,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
    q['pid']=job.pid
    note(f'Plan A R0 started from 6M, pid {job.pid}')
    seen=set()
    while True:
        code=job.poll()
        path=out/key/'checkpoints.json'
        if path.exists():
            for pt in read(path):
                n=pt['steps']
                if n in seen:continue
                evaluate(0,n);seen.add(n)
                q['completed']=len(seen)-1;save('running')
        if code!=None:
            assert code==0,code
            break
        time.sleep(2)
    assert seen==set(levels)
    summary=read(out/key/'summary.json')
    assert summary['reloaded'] and summary['steps']==10000000 and summary['adam_steps']==390650
    evaluate(0,10000000,True)
    evaluate(0,10000000,'fresh')
    note('Development and held-out evaluations complete.')
    save('done')
if __name__=='__main__':
    try:main()
    except Exception:
        q['error']=traceback.format_exc()[-1500:]; print(q['error'],flush=True);save('failed');raise
