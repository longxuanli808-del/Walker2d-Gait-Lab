"""Paired CPU PPO. One independent process per group, four physics workers of 32."""
import shutil,os,sys,json,time,traceback,hashlib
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
    from bilateral import TwinPolicy,PooledStats
    from sample import action,TASK,preview
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    from protocol import setting
    reward_name,target=setting(group)
    assert reward_name==group and target is None
    study=json.loads((here/'study.json').read_bytes())
    resume=study
    resumed=resume['checkpoint']['steps']
    assert resumed==18000000 and total==26000000 and resume['source']=='p4e11/heel1-47401'
    src=root/'checkpoints'/resume['source']/('step-'+str(resume['checkpoint']['steps']))
    model=src.with_suffix('.zip')
    normpath=src.with_suffix('.pkl')
    assert sha(model)==resume['checkpoint']['model'] and sha(normpath)==resume['checkpoint']['norm']
    saves={resumed,*study['levels']}
    clips=saves | {resumed+i for i in (6400,25600,51200)} | {base+i*102400 for base in range(resumed,total,2000000) for i in range(1,20)}
    previews=[]
    rewards=[]
    spec=dict(run=name,group=group,task=TASK,start=stamp(),seed=seed,split=mode,
        reward_arm=reward_name,cpu=True,workers=4,envs=128,steps=total,rollout=50,last_of_each_2M=25,epochs=10,batch_size=256,lr=study["lr"],source=resume["source"],checkpoint=resume["checkpoint"],target_kl=target,
        policy="TwinPolicy",feature_stats="pooled",mlp=[64,64],gamma=.99,gae_lambda=.95,norm_obs=True,norm_rew=True,device='cpu',save=sorted(saves),
        clips=sorted(clips),files={x.name:sha(x) for x in here.iterdir() if x.suffix in ('.py','.json')},
        lock=sha(root/'requirements-lock.txt'),versions={m.__name__:m.__version__ for m in [torch,mujoco,np,gymnasium,stable_baselines3]})
    publish(out/'config.json',spec)
    vec=VecNormalize.load(str(normpath),make_vec(TASK,128,reward_name))
    assert isinstance(vec.obs_rms,PooledStats)
    vec.training=True
    vec.norm_reward=True
    proc=psutil.Process()
    episode_lengths=deque(maxlen=100)
    lens=np.zeros(128,np.int32)
    last=0.
    start=None
    trace=[]
    class Watch(BaseCallback):
        def _on_step(self):
            rewards.append(float(vec.get_original_reward().mean()))
            notes=[x['foot_trace'] for x in self.locals['infos']]
            assert all(x[0]==(self.num_timesteps-resumed)//128 for x in notes)
            trace.extend(notes)
            lens[:]+=1
            for i in np.flatnonzero(self.locals['dones']):
                st['episodes']+=1
                st['falls']+=int(not self.locals['infos'][i]['TimeLimit.truncated'])
                episode_lengths.append(int(lens[i]))
                lens[i]=0
            return True
    def update(s,model):
        mem=psutil.virtual_memory()
        if mem.available<1400*2**20:raise MemoryError('Available memory below 1.4 GiB')
        elapsed=time.monotonic()-start if start is not None else 0.
        rss=sum(z.memory_info().rss for z in [proc,*proc.children(recursive=True)] if z.is_running())
        row=dict(steps=s,elapsed=round(elapsed,2),fps=round((s-resumed)/max(.001,elapsed),1),
            availableGB=round(mem.available/1e9,2),availableGiB=round(mem.available/2**30,2),systemGiB=round(mem.total/2**30,2),
            rssGiB=round(rss/2**30,3),cpu=psutil.cpu_percent(),ram=mem.percent,episodes=st['episodes'],falls=st['falls'],
            length=round(float(np.mean(episode_lengths)),3) if episode_lengths else None)
        def metric(k):
            m=model.logger.name_to_value.get("train/"+k) if s>resumed else None
            return float(m) if m is not None and np.isfinite(m) else None
        ent=metric("entropy_loss")
        row.update(iterations=st.get("iterations",0)+int(s>resumed),reward=float(np.mean(rewards)) if rewards else None,
          entropy=-ent if ent is not None else None,kl=metric("approx_kl"),std=metric("std"),loss=metric("loss"),
          value_loss=metric("value_loss"),policy_loss=metric("policy_gradient_loss"),clip_fraction=metric("clip_fraction"))
        # The optimizer counter counts actual minibatch Adam steps, even in partial epochs.
        adam=int(next(iter(model.policy.optimizer.state.values()))['step'].item())-312520
        if 0<s-resumed<=64000:row['rollout_hash']=st['rollout_hash']
        prev=st.get('steps',0)
        expected=10*((s-prev+255)//256)
        taken=adam-st.get('adam_steps',0)
        assert taken==expected
        row.update(adam_steps=adam,used_minibatches=taken,planned_minibatches=expected,
                   short_update=(taken<expected),epochs_entered=model._n_updates-12520)
        if trace:
            a=np.array(trace)
            assert len(trace)==s-prev
            row.update(phase_index=int((prev-resumed)//2000000+1),load_count=int(a[:,1].sum()),
              stage_count=int(a[:,2].sum()),two_cm_count=int(a[:,3].sum()),
              heel_reward=float(a[:,4].mean()),root_z=float(a[:,5].mean()),startup_adjustment=float(a[:,6].mean()),posture_credit=float(a[:,7].mean()))
            trace.clear()
        rewards.clear()
        st.update(row)
        with (out/'metrics.jsonl').open('a',encoding='utf8') as f:print(json.dumps(row),file=f)
    def snapshot(net,s):
        if s in saves:
            path=ck/f'step-{s}'
            if s>resumed:
                net.save(str(path)+'.zip')
                vec.save(str(path)+'.pkl')
            else:
                shutil.copyfile(model,path.with_suffix('.zip'))
                shutil.copyfile(normpath,path.with_suffix('.pkl'))
            st['checkpoints'].append(dict(steps=s,model=sha(path.with_suffix('.zip')),norm=sha(path.with_suffix('.pkl'))))
            publish(out/'checkpoints.json',st['checkpoints'])
        if s in clips:
            signal=preview(net,vec,s,out,group[:-1],seed=483000)
            signal.update({k:st[k] for k in ('steps','length','iterations','reward','entropy','std','kl','loss','policy_loss','value_loss','clip_fraction')})
            previews.append(signal)
            publish(out/'previews.json',previews)
            st['clips'].append(s)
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
            if self.num_timesteps-resumed<=64000:
                rb=self.rollout_buffer
                st['rollout_hash']=hashlib.sha256(b''.join(getattr(rb,k).tobytes() for k in
                   ('observations','actions','rewards','episode_starts','values','returns','advantages'))).hexdigest()
                if self.num_timesteps-resumed==6400:
                    st['first_rollout']=st['rollout_hash']
                    st['common_rollout']=hashlib.sha256(b''.join(getattr(rb,k).tobytes() for k in
                       ('observations','actions','episode_starts','values'))).hexdigest()
            super().train()
            s=self.num_timesteps
            update(s,self)
            snapshot(self,s)
            now=time.monotonic()
            if s in saves or now-last>3:
                record()
                log(f'{s:,} / {total:,}  ·  {s/total:.1%}  ·  {st["fps"]:,.0f} steps/s  ·  RAM available {st["availableGiB"]:.1f} GiB  ·  Mean length (100 episodes) {st["length"]} steps')
                last=now
    try:
        net=CPUWalker.load(str(model),env=vec,device='cpu',force_reset=True,learning_rate=spec['lr'],seed=seed)
        assert isinstance(net.policy,TwinPolicy) and net.num_timesteps==resumed and net._n_updates==40690
        assert net.n_steps==50 and net.batch_size==256 and net.n_epochs==10 and net.lr_schedule(1.)==spec['lr']
        assert {int(x['step'].item()) for x in net.policy.optimizer.state.values()}=={1015690}
        net.set_random_seed(seed)
        assert net.target_kl==target
        st['initial']=hashlib.sha256(b''.join(x.detach().cpu().numpy().tobytes() for x in net.policy.parameters())).hexdigest()
        update(resumed,net)
        snapshot(net,resumed)
        record(status='running')
        start=time.monotonic()
        net.learn(total_timesteps=total-resumed,reset_num_timesteps=False,callback=Watch())
        assert net.num_timesteps==total and st["iterations"]==313*(total//2000000) and st['clips']==sorted(clips)
        assert all(torch.isfinite(x).all() for x in net.policy.parameters())
        record(status='evaluating')
        base=ck/f'step-{total}'
        loaded=PPO.load(str(base)+'.zip',device='cpu')
        norm=VecNormalize.load(str(base)+'.pkl',DummyVecEnv([lambda:gymnasium.make(TASK)]))
        norm.training=False
        norm.norm_reward=False
        assert all(torch.equal(a,b) for a,b in zip(loaded.policy.parameters(),net.policy.parameters()))
        assert loaded.num_timesteps==total and loaded._n_updates==12520+40690
        assert {int(x['step'].item()) for x in loaded.policy.optimizer.state.values()}=={312520+1015690}
        x=norm.reset()[0]
        assert np.allclose(action(loaded,norm,x),action(net,vec,x),atol=1e-6)
        metrics={"action_check":True}
        norm.close()
        summary=dict(steps=total,group=group,first_rollout=st["first_rollout"],metrics=metrics,initial=st['initial'],updates=net._n_updates-12520,adam_steps=st['adam_steps'],
                     elapsed=time.monotonic()-start,reloaded=True,completed=stamp(),episodes=st['episodes'])
        publish(out/'summary.json',summary)
        log('Reloaded final policy verified. '+json.dumps(metrics,ensure_ascii=False))
        record(status='done',metrics=metrics,elapsed=summary['elapsed'])
    finally:
        vec.close()
if __name__=='__main__':
    assert os.environ['USERNAME'].lower()=='local_runner' and root==Path('.')
    assert Path(sys.prefix).resolve()==root/'.venv'
    mode,group,seed=sys.argv[1:]
    seed=int(seed)
    from protocol import budget,plan,jobkey
    name=here.name
    assert (mode,group[:-1],seed) in plan and group[-1] in '01'
    total=budget(mode)
    key=jobkey(group,seed)
    ck=root/'checkpoints'/name/key
    out=root/'results'/name/key
    for d in [ck,out]:
        assert not any(q.is_symlink() or q.is_junction() for q in (d,*d.parents))
        d.mkdir()
    os.chdir(root)
    from sample import publish
    st=dict(run=name,seed=seed,status='waiting',group=group,steps=18000000,iterations=2817,adam_steps=703170,total=total,fps=0,clips=[],checkpoints=[],episodes=0,falls=0)
    record()
    try:run()
    except BaseException as e:
        traceback.print_exc()
        record(status='failed',error=str(e)[:256])
        log('Interrupted '+str(e)[:200])
        raise

