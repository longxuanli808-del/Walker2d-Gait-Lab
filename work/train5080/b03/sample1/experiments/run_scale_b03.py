"""Run or resume one measurement for each of twenty configurations, sequentially."""
from pathlib import Path
import argparse,sys,subprocess,os,json,hashlib,time
root=Path(__file__).resolve().parents[1]

def cases():
    for name in ('Walker2d-v5','Humanoid-v5'):
        for n in (16,32,64,128,200):
            for device in ('cpu','cuda'):
                yield name,device,n
def note(text):
    msg=time.strftime('%H:%M:%S')+' '+text
    print(msg,flush=True)
    with (root/'logs/progress.log').open('a',encoding='utf-8') as f:print(msg,file=f)
def main():
    import msvcrt,psutil
    ap=argparse.ArgumentParser()
    ap.add_argument('--run',default='b03')
    args=ap.parse_args()
    assert args.run=='b03' and os.environ['USERNAME']=='local_runner'
    assert Path(sys.prefix).resolve()==root/'.venv'
    os.chdir(root)
    folder=root/'results'/'benchmarks'/args.run
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'run.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        manifest={f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in
                  ('experiments/ppo_bench_b03.py','experiments/grouped_vec_b03.py','experiments/run_scale_b03.py','requirements-lock.txt')}
        info=folder/'manifest.json'
        if info.exists():assert json.loads(info.read_text())==manifest
        else:
            info.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
            note('[b03] 并行测试开始，16 组新配置和 4 组对照。每组预热 6,400 步，计时 128,000 步。')
        for idx,(name,device,n) in enumerate(cases(),1):
            path=folder/(name+'_'+device+'_'+str(n)+'.json')
            if path.exists():
                r=json.loads(path.read_text(encoding='utf-8'))
                assert (r['env'],r['device'],r['n_envs'],r['steps'],r['weights_changed'],r['finite'])==(name,device,n,128000,True,True)
                print('Reusing completed',path.name)
                continue
            if (folder/'STOP').exists():note('基准测试已暂停');return
            for wait in range(13):
                if psutil.virtual_memory().available>4500*2**20:break
                if wait==12:raise RuntimeError('RAM headroom under 4500 MiB')
                note('等待空闲内存，5 秒后重新检查')
                time.sleep(5)
            cmd=[sys.executable,'-I','-B','-X','utf8','-u','experiments/ppo_bench_b03.py','--env',name,
                 '--device',device,'--n',str(n),'--group',str(idx)+'/20','--run',args.run]
            subprocess.run(cmd,timeout=900,check=True)
            if not path.exists():raise RuntimeError('Missing result')
        note('[b03] 20/20 基准测试已完成，正在整理实测结果。没有启动正式训练。')
if __name__=='__main__': main()
