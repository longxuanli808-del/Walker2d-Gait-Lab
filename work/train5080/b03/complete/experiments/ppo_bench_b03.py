"""Throughput only. One independent SB3 job per process. Never save or reuse the policy."""
import argparse, datetime, json, os, sys, time, threading, statistics, subprocess, math
from pathlib import Path
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
ROOT=Path(__file__).resolve().parents[1]
ROLLOUT=6400
LOG=ROOT/'logs/progress.log'
def status(text):
    msg=time.strftime('%H:%M:%S')+' '+text
    with LOG.open('a',encoding='utf-8') as f: print(msg,file=f)
    print(msg,flush=True)

def simple_stat(samples,field,func=max):
    seq=[s[field] for s in samples if s.get(field) is not None]
    return round(func(seq),3) if seq else None

def run(args):
    assert Path(sys.prefix).resolve()==ROOT/'.venv' and os.environ['USERNAME']=='local_runner'
    assert args.steps==128000 and args.steps%ROLLOUT==0
    assert ROLLOUT%args.n==0 and ROLLOUT%256==0
    assert args.run=='b03'
    assert args.run.isalnum() and args.run.isascii()
    os.chdir(ROOT)
    target=ROOT/'results'/'benchmarks'/args.run
    target.mkdir(exist_ok=True,parents=True)
    key=f'{args.env}_{args.device}_{args.n}'
    out=target/(key+'.json')
    if out.exists(): raise FileExistsError(out)
    label=f'[b03 {args.group}] {args.env} {args.device.upper()} ×{args.n}'
    status(label+' 准备环境，预热 6,400 步不计时。')
    import psutil
    import torch
    import gymnasium as gym
    import numpy as np
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    from torch.utils.tensorboard import SummaryWriter
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cuda=args.device=='cuda'
    if cuda and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
    if args.n==1:
        env=DummyVecEnv([lambda:gym.make(args.env)])
    else:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from grouped_vec_b03 import make_vec
        env=make_vec(args.env,args.n)
    logdir=ROOT/'logs'/'benchmark'/args.run/key
    done=threading.Event()
    writer=None
    rows=[]; samples=[]; issues=[]
    def watch():
        psutil.cpu_percent()
        while not done.is_set():
            t=time.perf_counter()
            vm=psutil.virtual_memory()
            observation={'seconds':round(t-start[0],4),'cpu':psutil.cpu_percent(),'ram':vm.percent,'free':vm.available/2**30}
            try:
                data=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,temperature.gpu',
                   '--format=csv,noheader,nounits'],timeout=4,stderr=subprocess.DEVNULL).decode('ascii').splitlines()[0]
                for k,v in zip(('gpu_mib','gpu_util','gpu_temp'),data.split(',')):
                    if v.strip().isdigit(): observation[k]=int(v.strip())
            except (ValueError,OSError,subprocess.SubprocessError,IndexError):
                pass
            samples.append(observation)
            if vm.available<1500*2**20:issues.append('Available RAM below 1500 MiB')
            if observation.get('gpu_temp',0)>=85:issues.append('GPU temperature >=85 C')
            done.wait(max(0,1-(time.perf_counter()-t)))
    watcher=threading.Thread(target=watch,daemon=True)
    def sync():
        if cuda:torch.cuda.synchronize()
    start=[]; clock=[]; last=[]; baseline=[]; stamp=[]
    class TimedPPO(PPO):
        def train(self):
            if issues:raise RuntimeError(issues[0])
            sync()
            before=time.perf_counter()
            super().train()
            sync()
            finish=time.perf_counter()
            steps=self.num_timesteps-ROLLOUT
            if not steps:
                baseline.extend(p.detach().cpu().clone() for p in self.policy.parameters())
                if cuda:torch.cuda.reset_peak_memory_stats()
                status(label+f' 开始计时 0 / {args.steps:,} 步')
                stamp.append(datetime.datetime.now(datetime.timezone.utc).isoformat())
                start.append(time.perf_counter());clock.append(start[0]);last.append(start[0])
                watcher.start()
                return
            elapsed=finish-start[0]
            speed=steps/elapsed
            rows.append(dict(steps=steps,elapsed=elapsed,update=finish-before,
                             rollout_and_overhead=before-clock[0],fps=speed))
            clock[0]=finish
            writer.add_scalar('speed/steps_per_second',speed,steps)
            writer.add_scalar('progress/percent',100*steps/args.steps,steps)
            if samples:
                for field in ('gpu_mib','gpu_util','gpu_temp','ram','cpu'):
                    if field in samples[-1]:writer.add_scalar('system/'+field,samples[-1][field],steps)
            if finish-last[0]>=2 or steps==args.steps or steps==ROLLOUT:
                status(label+f' {steps:,}/{args.steps:,} 步 {steps/args.steps:.1%} | {speed:,.0f} 步/秒')
                last[0]=finish
    try:
        writer=SummaryWriter(str(logdir),flush_secs=3)
        model=TimedPPO('MlpPolicy',env,device=args.device,n_steps=ROLLOUT//args.n,
                 batch_size=256,n_epochs=10,learning_rate=0.0003,seed=42,verbose=0,
                 policy_kwargs=dict(net_arch=dict(pi=[64,64],vf=[64,64])))
        if model.device.type!=args.device:raise RuntimeError('Unexpected policy device')
        model.learn(total_timesteps=args.steps+ROLLOUT)
        done.set();watcher.join(timeout=6)
        assert len(rows)==args.steps//ROLLOUT and rows[-1]['steps']==args.steps
        params=[p.detach().cpu() for p in model.policy.parameters()]
        assert all(torch.isfinite(p).all().item() for p in params)
        assert any(not torch.equal(a,b) for a,b in zip(params,baseline))
        assert model._n_updates==10*(args.steps//ROLLOUT+1)
        if issues:raise RuntimeError(issues[0])
        secs=rows[-1]['elapsed']
        result=dict(run=args.run,env=args.env,device=args.device,n_envs=args.n,group=args.group,
            workers=0 if args.n==1 else min(args.n,8), steps=args.steps,seconds=secs,fps=args.steps/secs,
            mean_update_seconds=statistics.mean(x['update'] for x in rows),time_utc=stamp[0],
            gpu_peak_mib=simple_stat(samples,'gpu_mib'),gpu_util_max=simple_stat(samples,'gpu_util'),
            gpu_temp_max=simple_stat(samples,'gpu_temp'),cpu_avg=simple_stat(samples[1:] or samples,'cpu',statistics.mean),
            ram_peak_pct=simple_stat(samples,'ram'),ram_min_avail_gib=simple_stat(samples,'free',min),
            torch_alloc_mib=torch.cuda.max_memory_allocated()/2**20 if cuda else None,
            torch_reserved_mib=torch.cuda.max_memory_reserved()/2**20 if cuda else None,
            seed=42,warmup=ROLLOUT,rollout=ROLLOUT,batch_size=256,n_epochs=10,
            weights_changed=True,finite=True,steps_per_rollout=ROLLOUT,threads=1,
            samples=samples,iterations=rows)
        temp=out.with_suffix('.tmp')
        temp.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        temp.replace(out)
        status(label+f' 完成 {secs:.2f} 秒 | {args.steps/secs:,.0f} 步/秒')
    finally:
        done.set()
        if watcher.is_alive():watcher.join(timeout=6)
        if writer:writer.close()
        env.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--env',choices=['Walker2d-v5','Humanoid-v5'],required=True)
    parser.add_argument('--device',choices=['cpu','cuda'],required=True)
    parser.add_argument('--n',type=int,choices=[16,32,64,128,200],required=True)
    parser.add_argument('--steps',type=int,default=128000)
    parser.add_argument('--group',required=True)
    parser.add_argument('--run',required=True)
    try:run(parser.parse_args())
    except Exception as exc:
        status('基准组中止 '+type(exc).__name__+' '+str(exc)[:160])
        raise
