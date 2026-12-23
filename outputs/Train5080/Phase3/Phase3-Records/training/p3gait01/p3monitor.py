"""Phase 3 read-only replication monitor."""
from pathlib import Path
from datetime import datetime
import sys,time,json,subprocess
import psutil
base=Path('./results/p3gait01')
def read(f):
 try:return json.loads(f.read_bytes())
 except (OSError,ValueError):return {}
def main():
 print('Walker2d-v5  /  Phase 3  /  CPU PPO  |  Stop this view with Ctrl+C.')
 psutil.cpu_percent(None);time.sleep(.3)
 while True:
    q=read(base/'queue.json')
    mem=psutil.virtual_memory()
    print('\n'+datetime.now().strftime('%H:%M:%S')+f'  Windows  |  CPU {psutil.cpu_percent(None):.1f}%  |  RAM available {mem.available/2**30:.2f} / {mem.total/2**30:.2f} GiB')
    total=0
    for seed in (101,302):
        for g in 'ab':
            k=f'p3{g}{seed}'
            s=read(base/k/'state.json')
            n=s.get('steps',0);total+=n
            bar=('#'*int(n/500000)).ljust(20,'-')
            label=s.get('status','queued')
            print(f"{seed}  {g.upper()}  [{bar}]  {n/10000000:5.1%}  {n:10,}  {label:<11}  {s.get('fps',0):6,.0f} steps/s")
    print(f"Training   {total:10,} / 40,000,000   {q.get('status','waiting')}")
    u=read(base/'diagnostics'/'status.json')
    print('Gait audit   '+str(u.get('message','pending')))
    try:
        txt=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu','--format=csv,noheader,nounits'],encoding='utf8',timeout=3,stderr=subprocess.DEVNULL)
        a,b,c,d=txt.splitlines()[0].split(', ')
        print(f'GPU {a}%  |  VRAM {b} / {c} MiB  |  {d} C')
    except (OSError,subprocess.SubprocessError,ValueError,IndexError):pass
    if '--once' in sys.argv:break
    time.sleep(2)
if __name__=='__main__':
 try:main()
 except (KeyboardInterrupt,BrokenPipeError):pass

