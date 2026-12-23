"""Phase 4E.13. Fixed R0 reference and extended R1. Keep the prior scoring code."""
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
q=dict(history=[],status='testing',completed=0,maximum=4,keys=keys)
lock={f.name:sha(f) for f in base.iterdir() if f.suffix in ('.py','.json')}
def check():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==root/'.venv'
    assert parent=='p4e06' and spec['seed']==37401 and levels==[2000000,4000000,6000000,8000000,10000000]
    assert sha(root/'requirements-lock.txt')==spec['requirements']
    assert read(old/'queue.json')['status']=='done'
    pr.selftest();detector.selftest();ac.sensors.selftest()
    for f,h in lock.items():
        if f not in ('batch.py','acquire.py','study.json','train.py'):
            assert h==sha(safe(root/'training'/parent/f)),f
    for i,key in enumerate(keys):
        cfg=old/key/'config.json'
        assert sha(safe(cfg))==spec['configs'][key]
        data=read(cfg)
        assert data['seed']==37401 and data['steps']==2000000 and data['lock']==spec['requirements']
        assert read(old/key/'checkpoints.json')[-1]==spec['checkpoints'][key]
        path=safe(root/'checkpoints'/parent/key/'step-2000000')
        for ext,c in [('.zip','model'),('.pkl','norm')]:
            assert sha(safe(path.with_suffix(ext)))==spec['checkpoints'][key][c]
        if i:
            assert data['reward_arm']=='flight1' and data['files']['gait_reward.py']==lock['gait_reward.py']
            net=ac.PPO.load(str(path.with_suffix('.zip')),device='cpu')
            assert net.num_timesteps==2000000 and net._n_updates==3130 and isinstance(net.policy,TwinPolicy)
            assert {int(x['step'].item()) for x in net.policy.optimizer.state.values()}=={78130}
            assert net.lr_schedule(1.)==.0003 and net.target_kl is None and net.n_steps==50 and net.batch_size==256
            vec=ac.VecNormalize.load(str(path.with_suffix('.pkl')),ac.DummyVecEnv([lambda:gym.make('Walker2d-v5')]))
            assert isinstance(vec.obs_rms,PooledStats) and vec.norm_obs and vec.norm_reward
            print('V3 independent, recovered flight1 policy, normalization, Adam 78130, PPO 3130.',flush=True);vec.close()
    assert psutil.virtual_memory().available>5*2**30 and shutil.disk_usage(root).free>5*2**30
def save(s):
    q.update(status=s,time=now())
    publish(out/'queue.json',q)
def note(msg):
    print(now(),msg,flush=True)
    q['history'].append(msg);save('running')
def prepare():
    key=keys[0]
    (out/key).mkdir();(ck/key).mkdir()
    for ext in ('.zip','.pkl'):
        shutil.copyfile(safe(root/'checkpoints'/parent/key/('step-2000000'+ext)),ck/key/('step-2000000'+ext))
    publish(out/key/'checkpoints.json',[spec['checkpoints'][key]])
    path=ck/key/'step-2000000'
    net=ac.PPO.load(str(path.with_suffix('.zip')),device='cpu')
    vec=ac.VecNormalize.load(str(path.with_suffix('.pkl')),ac.DummyVecEnv([lambda:gym.make('Walker2d-v5')]))
    vec.training=False;vec.norm_reward=False
    signal=preview(net,vec,2000000,out/key,'flight',seed=spec['preview'])
    publish(out/key/'previews.json',[dict(signal,steps=2000000)])
    vec.close()
def evaluate(i,n,hold=False):
    start=spec['hold' if hold else 'dev']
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
    if not hold and n==2000000:
        assert scores==read(old/'diagnostics'/(tag+'.scores.json')), 'Inherited trajectory scores differ: '+tag
    v=pr.label(rows)
    q.setdefault('scores',{})[tag]=v
    note(f"{tag} walks {v['walking']}/20 strict {v['strict_walks']} affected {v['symptom_n']}")
def main():
    assert run=='p4e13' and not (out/'queue.json').exists()
    publish(out/'locked.json',dict(time=now(),files=lock));save('testing')
    check()
    ac.out.mkdir()
    key=keys[1]
    with (logs/(key+'.log')).open('xb') as f:
        job=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(base/'train.py'),'pilot','flight1','37401'],cwd=root,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
    q['pid']=job.pid
    note(f'R1 started from 2M, pid {job.pid}')
    prepare()
    evaluate(0,2000000)
    seen=set()
    while True:
        code=job.poll()
        path=out/key/'checkpoints.json'
        if path.exists():
            for pt in read(path):
                n=pt['steps']
                if n in seen:continue
                evaluate(1,n);seen.add(n)
                q['completed']=len(seen)-1;save('running')
        if code!=None:
            assert code==0,code
            break
        time.sleep(2)
    assert seen==set(levels)
    summary=read(out/key/'summary.json')
    assert summary['reloaded'] and summary['steps']==10000000 and summary['adam_steps']==390650
    for i,n in [(0,2000000),(1,2000000),(1,10000000)]:evaluate(i,n,True)
    note('Development and held-out evaluations complete.')
    save('done')
if __name__=='__main__':
    try:main()
    except Exception:
        q['error']=traceback.format_exc()[-1500:]; print(q['error'],flush=True);save('failed');raise
