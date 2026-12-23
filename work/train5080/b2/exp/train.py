"""B2 CPU baseline. Windows spawn workers must only import stdlib at module load."""
import sys, time, os, shutil, hashlib, math, traceback, subprocess, threading
from pathlib import Path
from collections import deque
from datetime import datetime, timezone
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
def log(message):
    text=time.strftime('%H:%M:%S')+' ['+RUN+'] '+message
    for f in [ROOT/'logs/progress.log',OUT/'progress.log']:
        with f.open('a',encoding='utf8') as fd: print(text,file=fd)
    print(text,flush=True)
def record(**kw):
    ST.update(kw)
    ST['updated']=stamp()
    publish(OUT/'state.json',ST)
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def run():
    log('开始启动训练环境，正在加载 MuJoCo 与 PPO。')
    import psutil, numpy as np, torch, gymnasium, mujoco, stable_baselines3
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback
    from stable_baselines3.common.vec_env import VecNormalize,DummyVecEnv
    from torch.utils.tensorboard import SummaryWriter
    from grouped_vec_b03 import make_vec
    from motion import clip,evaluation,action,TASK
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    desc=dict(task=TASK,run=RUN,start=stamp(),n_envs=128,workers=8,n_steps=50,final_steps_per_env=25,
              steps=TOTAL,epochs=10,batch_size=256,learning_rate=0.0003,seed=42,device='cpu',policy='MlpPolicy',net_arch=[64,64],
              obs_normalization=True,reward_normalization=True,clip_obs=10,clip_reward=10,
              gamma=.99,gae_lambda=.95,eval_seeds=[91000,91000+NTEST-1],clip_seed=73000,eval_episodes=NTEST,
              software={s.__name__:s.__version__ for s in (gymnasium,stable_baselines3,mujoco,torch,np)},
              files={f.name:sha(f) for f in HERE.glob('*.py')},lockfile=sha(ROOT/'requirements-lock.txt'),
              milestones=ST['milestones'])
    publish(OUT/'config.json',desc)
    raw=make_vec(TASK,128)
    vec=VecNormalize(raw,norm_obs=True,norm_reward=True,clip_obs=10.,clip_reward=10.,gamma=.99)
    tb=SummaryWriter(str(LOGDIR),flush_secs=3)
    end=threading.Event()
    gpu=[None]
    def gputrack():
        while not end.is_set():
            try:
                v=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu','--format=csv,noheader,nounits'],timeout=4)
                gpu[0]=int(v.decode().strip().splitlines()[0])
            except Exception:gpu[0]=None
            end.wait(4)
    tracker=threading.Thread(target=gputrack,daemon=True)
    tracker.start()
    psutil.cpu_percent()
    meters=deque(maxlen=100)
    sizes=deque(maxlen=100)
    partial=np.zeros(128,np.float64)
    lens=np.zeros(128,np.int32)
    falls=episodes=0
    lastpublish=lastclip=0.
    marks=[]
    t0=0
    class Events(BaseCallback):
        def _on_step(self):
            nonlocal falls,episodes
            partial[:]+=vec.get_original_reward()
            lens[:]+=1
            for i in np.flatnonzero(self.locals['dones']):
                timeout=self.locals['infos'][i].get('TimeLimit.truncated',False)
                falls+=int(not timeout)
                episodes+=1
                meters.append(float(partial[i]))
                sizes.append(int(lens[i]))
                partial[i]=0
                lens[i]=0
            return True
    def update_stats(steps):
        vm=psutil.virtual_memory()
        if vm.available<1400*2**20:raise RuntimeError('RAM headroom below 1.4 GiB')
        elapsed=time.monotonic()-t0
        values=dict(steps=steps,elapsed=round(elapsed,2),fps=round(steps/max(.001,elapsed),1),
                cpu=psutil.cpu_percent(),ram=vm.percent,gpu=gpu[0],falls=falls,episodes=episodes,
                reward=round(float(np.mean(meters)),3) if meters else None,
                length=round(float(np.mean(sizes)),3) if sizes else None)
        ST.update(values)
        if meters:ST['history'].append(dict(steps=steps,reward=values['reward'],length=values['length']))
        for k in ['cpu','gpu','ram','fps','reward','length','falls','episodes']:
            if values[k] is not None:tb.add_scalar('b2/'+k,values[k],steps)
        tb.add_scalar('b2/percent',100*steps/TOTAL,steps)
        with (OUT/'metrics.jsonl').open('a',encoding='utf8') as f:print(json.dumps(values,allow_nan=False),file=f)
    def snapshot(net,steps,save):
        nonlocal lastclip
        if save:
            base=CKPT/f'step-{steps}'
            net.save(str(base)+'.zip')
            vec.save(str(base)+'.pkl')
            marks.append(dict(steps=steps,model=sha(base.with_suffix('.zip')),norm=sha(base.with_suffix('.pkl'))))
            publish(OUT/'checkpoints.json',marks)
        preview=clip(net,vec,steps,OUT)
        ST['clips'].append(steps)
        lastclip=time.monotonic()
        if save:log(f'已保存 {steps:,} 步策略、归一化参数和 8 秒评估片段，片段包含 {preview["episodes"]} 个回合。')
    class CPUWalker(PPO):
        def collect_rollouts(self,env,callback,rollout_buffer,n_rollout_steps):
            remaining=(TOTAL-self.num_timesteps)//128
            if remaining<n_rollout_steps:
                assert remaining==25
                # SB3 resets this buffer at each rollout. Last minibatch has 128 transitions.
                rollout_buffer.buffer_size=remaining
                n_rollout_steps=remaining
            return super().collect_rollouts(env,callback,rollout_buffer,n_rollout_steps)
        def train(self):
            nonlocal lastpublish
            super().train()
            s=self.num_timesteps
            update_stats(s)
            save=s in ST['milestones']
            if save or time.monotonic()-lastclip>=12:
                snapshot(self,s,save)
            now=time.monotonic()
            if save or now-lastpublish>=2 or s==6400:
                record()
                log(f'{s:,}/{TOTAL:,} 步 {s/TOTAL:.1%}  |  {ST["fps"]:,.0f} 步/秒  |  近100回合原始回报 {ST["reward"]}  |  平均时长 {ST["length"]} 步  |  累计提前终止 {falls:,}')
                lastpublish=now
    try:
        net=CPUWalker('MlpPolicy',vec,device='cpu',n_steps=50,batch_size=256,n_epochs=10,learning_rate=.0003,
                      seed=42,verbose=0,policy_kwargs=dict(net_arch=dict(pi=[64,64],vf=[64,64])))
        assert net.device.type=='cpu'
        snapshot(net,0,True)
        record()
        initial=evaluation(net,vec,OUT,0,NTEST)
        log(f'0 步独立评估 {NTEST} 回合，平均前进 {initial["means"]["distance"]:.2f} 米，平均存活 {initial["means"]["seconds"]:.2f} 秒。')
        log(f'Walker2d-v5 | CPU | 8 进程 × 16 环境，共享一个策略 | 目标 {TOTAL:,} 步')
        record(status='running')
        t0=time.monotonic()
        net.learn(total_timesteps=TOTAL,callback=Events())
        train_seconds=time.monotonic()-t0
        assert int(net.num_timesteps)==TOTAL and len(marks)==len(ST['milestones'])
        assert all(torch.isfinite(z).all() for z in net.policy.parameters())
        assert ST['history'] and marks[0]['model']!=marks[-1]['model']
        record(status='evaluating')
        log('训练结束。正在重载已保存的模型和归一化参数，并使用独立种子复测。')
        base=CKPT/f'step-{TOTAL}'
        loaded=PPO.load(str(base)+'.zip',device='cpu')
        single=DummyVecEnv([lambda:gymnasium.make(TASK)])
        norm=VecNormalize.load(str(base)+'.pkl',single)
        norm.training=False
        norm.norm_reward=False
        sample=single.reset()[0]
        assert np.allclose(action(net,vec,sample),action(loaded,norm,sample),atol=1e-6)
        assert all(torch.equal(a,b) for a,b in zip(net.policy.parameters(),loaded.policy.parameters()))
        def beat(n):
            if n%4==0 or n==NTEST:record(evaluated=n)
        final=evaluation(loaded,norm,OUT,TOTAL,NTEST,beat)
        norm.close()
        for k in ('steps','seconds','distance','reward','speed'):
            tb.add_scalar('eval/'+k,initial['means'][k],0)
            tb.add_scalar('eval/'+k,final['means'][k],TOTAL)
        tb.flush()
        result=dict(run=RUN,completed_utc=stamp(),steps=int(net.num_timesteps),updates=int(net._n_updates),
                training_seconds=round(train_seconds,3),reloaded=True,initial=initial['means'],final=final['means'],
                healthy_at_limit=final['healthy_at_limit'],n=NTEST,steps_per_env=TOTAL//128,
                train_terminations=falls,train_episodes=episodes)
        publish(OUT/'summary.json',result)
        record(status='done',summary=result)
        log(f'完成 | {NTEST} 回合复测，平均前进 {final["means"]["distance"]:.2f} 米，平均存活 {final["means"]["seconds"]:.2f} 秒。健康到达时限 {result["healthy_at_limit"]}/{NTEST}。')
    finally:
        end.set()
        tb.close()
        vec.close()
        tracker.join(4)

if __name__=='__main__':
    assert os.environ['USERNAME'].lower()=='local_runner' and ROOT==Path('.')
    assert Path(sys.prefix).resolve()==ROOT/'.venv'
    assert len(sys.argv)==2 and sys.argv[1] in ('probe','run')
    probe=sys.argv[1]=='probe'
    RUN='b2probe01' if probe else 'b2walk01'
    TOTAL=16000 if probe else 2000000
    NTEST=2 if probe else 20
    OUT=ROOT/'results'/RUN
    CKPT=ROOT/'checkpoints'/RUN
    LOGDIR=ROOT/'logs'/RUN
    os.chdir(ROOT)
    for directory in (OUT,CKPT,LOGDIR):
        assert directory.parent.is_dir() and not any(q.is_symlink() or q.is_junction() for q in (directory,*directory.parents))
        directory.mkdir()
    import json
    from motion import publish
    ST=dict(status='waiting',run=RUN,steps=0,total=TOTAL,elapsed=0,fps=0,cpu=None,gpu=None,ram=None,falls=0,
            reward=None,history=[],clips=[],milestones=([0,6400,TOTAL] if probe else [0,102400,300800,505600,1004800,1504000,TOTAL]))
    record()
    try:run()
    except BaseException as exc:
        traceback.print_exc()
        record(status='failed',error=str(exc)[:240])
        log('任务停止，详细信息见本次运行日志。'+str(exc)[:150])
        raise

