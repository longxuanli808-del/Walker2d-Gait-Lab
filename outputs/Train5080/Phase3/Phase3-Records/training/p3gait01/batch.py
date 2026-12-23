"""Run two matched replications. This queue never needs an external service."""
import json,sys,os,subprocess,pathlib,hashlib,time,traceback
from datetime import datetime,timezone
from pathlib import Path
base=Path(__file__).resolve().parent
root=base.parents[1]; run=base.name
out=root/'results'/run
logs=root/'logs'/run
def save(status,**kw):
 d=dict(status=status,time=datetime.now(timezone.utc).isoformat(),**kw)
 f=out/'queue.tmp'
 f.write_text(json.dumps(d),encoding='utf8');f.replace(out/'queue.json')
 print(d,flush=True)
def main():
 assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
 assert Path(sys.prefix).resolve()==root/'.venv'
 assert not (out/'queue.json').exists()
 with (out/'started.txt').open('x') as f:f.write(datetime.now(timezone.utc).isoformat())
 for seed in (101,302):
    procs=[]
    save('training',seed=seed)
    for g in ('A','B'):
        key='p3'+g.lower()+str(seed)
        with (logs/(key+'.log')).open('xb') as f:
            cmd=[sys.executable,'-I','-B','-X','utf8','-u',str(base/'train.py'),'run',g,str(seed)]
            p=subprocess.Popen(cmd,cwd=root,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
            procs.append((key,p))
    statuses={k:p.wait() for k,p in procs}
    if any(statuses.values()):raise RuntimeError(str(statuses))
    pair=[]
    for k,_ in procs:
        s=json.loads((out/k/'summary.json').read_bytes())
        assert s['reloaded'] and s['steps']==10000000
        pair.append(s['initial'])
    assert pair[0]==pair[1]
    save('verified',seed=seed)
 save('done')
if __name__=='__main__':
 try:main()
 except BaseException as e:save('failed',error=repr(e)[:180]);traceback.print_exc();sys.exit(1)

