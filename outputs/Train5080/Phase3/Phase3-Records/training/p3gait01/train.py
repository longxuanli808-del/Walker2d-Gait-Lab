"""Paired CPU PPO. One independent process per group, four physics workers of 32."""
import os,sys,json,time,traceback,hashlib
from pathlib import Path
from datetime import datetime,timezone
from collections import deque
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(here))
def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def log(s):
    line=f'{stamp()} {group} {s}'
    print(line,flush=True)
    with (out/'progress.log').open('a',encoding='utf8') as f:print(line,file=f)
def record(**kw):
    st.update(kw,updated=stamp())
    publish(out/'state.json',st)
def run():
    import psutil,numpy as np,torch,gymnasium,mujoco,stable_baselines3
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import DummyVecEnv,VecNormalize
    from vec import make_vec
    from sample import clip,evaluate,action,TASK
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    saves=set([0,6400,16000] if probe else [0,102400,505600,1004800,2000000,3004800,4000000,5004800,6000000,7004800,8000000,9004800,10000000])
    clips=saves | ({12800} if probe else {b+i*204800 for b in range(0,total,2_000_000) for i in range(1,10)})
    spec=dict(run=name,group=group,task=TASK,start=stamp(),seed=seed,clip_seed=84000,eval_seed=95000,
        cpu=True,workers=4,envs=128,steps=total,rollout=50,last_of_each_2M=25,epochs=10,batch_size=256,lr=.0003,
        mlp=[64,64],gamma=.99,gae_lambda=.95,norm_obs=True,norm_rew=True,device='cpu',save=sorted(saves),
        clips=sorted(clips),files={x.name:sha(x) for x in here.glob('*.py') if x.name!='watch.py'},
        lock=sha(root/'requirements-lock.txt'),versions={m.__name__:m.__version__ for m in [torch,mujoco,np,gymnasium,stable_baselines3]})
    publish(out/'config.json',spec)
    vec=VecNormalize(make_vec(TASK,128,group),norm_obs=True,norm_reward=True,clip_obs=10.,clip_reward=10.,gamma=.99)
    proc=psutil.Process()
    episode_lengths=deque(maxlen=100)
    lens=np.zeros(128,np.int32)
    last=0.
    start=None
    class Watch(BaseCallback):
        def _on_step(self):
            lens[:]+=1
            for i in np.flatnonzero(self.locals['dones']):
                st['episodes']+=1
                st['falls']+=int(not self.locals['infos'][i]['TimeLimit.truncated'])
                episode_lengths.append(int(lens[i]))
                lens[i]=0
            return True
    def update(s):
        mem=psutil.virtual_memory()
        if mem.available<1400*2**20:raise MemoryError('Available memory below 1.4 GiB')
        elapsed=time.monotonic()-start if start is not None else 0.
        rss=sum(z.memory_info().rss for z in [proc,*proc.children(recursive=True)] if z.is_running())
        row=dict(steps=s,elapsed=round(elapsed,2),fps=round(s/max(.001,elapsed),1),
            availableGB=round(mem.available/1e9,2),availableGiB=round(mem.available/2**30,2),systemGiB=round(mem.total/2**30,2),
            rssGiB=round(rss/2**30,3),cpu=psutil.cpu_percent(),ram=mem.percent,episodes=st['episodes'],falls=st['falls'],
            length=round(float(np.mean(episode_lengths)),3) if episode_lengths else None)
        st.update(row)
        with (out/'metrics.jsonl').open('a',encoding='utf8') as f:print(json.dumps(row),file=f)
    def snapshot(net,s):
        if s in saves:
            path=ck/f'step-{s}'
            net.save(str(path)+'.zip')
            vec.save(str(path)+'.pkl')
            st['checkpoints'].append(dict(steps=s,model=sha(path.with_suffix('.zip')),norm=sha(path.with_suffix('.pkl'))))
            publish(out/'checkpoints.json',st['checkpoints'])
        if s in clips:
            clip(net,vec,s,out,seed=84000)
            st['clips'].append(s)
            record()
        if s in saves and s!=total and s in (2000000,4000000,6000000,8000000) and not probe:
            st['metrics']=evaluate(net,vec,s,20,out)
            record()
    class CPUWalker(PPO):
        def collect_rollouts(self,env,callback,rollout_buffer,n_rollout_steps):
            boundary=min(total,(self.num_timesteps//2000000+1)*2000000)
            n=min((boundary-self.num_timesteps)//128,n_rollout_steps)
            assert n in (25,50)
            rollout_buffer.buffer_size=n
            return super().collect_rollouts(env,callback,rollout_buffer,n)
        def train(self):
            nonlocal last
            super().train()
            s=self.num_timesteps
            update(s)
            snapshot(self,s)
            now=time.monotonic()
            if s in clips or now-last>3:
                record()
                log(f'{s:,} / {total:,}  ·  {s/total:.1%}  ·  {st["fps"]:,.0f} steps/s  ·  RAM available {st["availableGiB"]:.1f} GiB  ·  Mean length (100 episodes) {st["length"]} steps')
                last=now
    try:
        net=CPUWalker('MlpPolicy',vec,device='cpu',n_steps=50,batch_size=256,n_epochs=10,learning_rate=.0003,
                 seed=seed,verbose=0,policy_kwargs=dict(net_arch=dict(pi=[64,64],vf=[64,64])))
        st['initial']=hashlib.sha256(b''.join(x.detach().cpu().numpy().tobytes() for x in net.policy.parameters())).hexdigest()
        update(0)
        snapshot(net,0)
        record(status='running')
        start=time.monotonic()
        net.learn(total_timesteps=total,callback=Watch())
        assert net.num_timesteps==total and st['clips']==sorted(clips)
        assert all(torch.isfinite(x).all() for x in net.policy.parameters())
        record(status='evaluating')
        base=ck/f'step-{total}'
        loaded=PPO.load(str(base)+'.zip',device='cpu')
        norm=VecNormalize.load(str(base)+'.pkl',DummyVecEnv([lambda:gymnasium.make(TASK)]))
        norm.training=False
        norm.norm_reward=False
        assert all(torch.equal(a,b) for a,b in zip(loaded.policy.parameters(),net.policy.parameters()))
        x=norm.reset()[0]
        assert np.allclose(action(loaded,norm,x),action(net,vec,x),atol=1e-6)
        metrics=evaluate(loaded,norm,total,2 if probe else 20,out)
        norm.close()
        summary=dict(steps=total,group=group,metrics=metrics,initial=st['initial'],updates=net._n_updates,
                     elapsed=time.monotonic()-start,reloaded=True,completed=stamp(),episodes=st['episodes'])
        publish(out/'summary.json',summary)
        log('Reloaded final policy evaluated. '+json.dumps(metrics,ensure_ascii=False))
        record(status='done',metrics=metrics,elapsed=summary['elapsed'])
    finally:
        vec.close()
if __name__=='__main__':
    assert os.environ['USERNAME'].lower()=='local_runner' and root==Path('.')
    assert Path(sys.prefix).resolve()==root/'.venv'
    mode,group,seed=sys.argv[1:]
    seed=int(seed)
    assert seed in (101,302)
    assert mode in ('probe','run') and group in ('A','B')
    probe=mode=='probe'
    name=here.name+('-probe' if probe else '')
    total=16000 if probe else 10000000
    key='p3'+group.lower()+str(seed)
    ck=root/'checkpoints'/name/key
    out=root/'results'/name/key
    for d in [ck,out]:
        assert not any(q.is_symlink() or q.is_junction() for q in (d,*d.parents))
        d.mkdir()
    os.chdir(root)
    from sample import publish
    st=dict(run=name,seed=seed,status='waiting',group=group,steps=0,total=total,fps=0,clips=[],checkpoints=[],episodes=0,falls=0)
    record()
    try:run()
    except BaseException as e:
        traceback.print_exc()
        record(status='failed',error=str(e)[:256])
        log('Interrupted '+str(e)[:200])
        raise

