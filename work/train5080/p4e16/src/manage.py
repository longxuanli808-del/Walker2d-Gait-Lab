"""Three-slot CPU replication runner. Independent policy fits, synchronized vector workers."""
import hashlib,json,time,sys,os,subprocess,traceback,shutil
from pathlib import Path
from datetime import datetime,timezone
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from compare import SEEDS,STAGES,PAIRS,outcome,eligible,validate
root=base.parents[1]
out=root/'results'/'p4e16'
ck=root/'checkpoints'/'p4e16'
logs=root/'logs'/'p4e16'
program=lambda a:'rapid' if a in ('B','C') else 'flight' if a in ('F0','F1') else 'toe'
parent={'V4':'V3','U':'V3','V3':'H','H':'C'}
# The first three independent fits start together. Feed the remaining slots as they free up.
order=[(0,'C'),(0,'B'),(0,'F0'),(0,'H'),(1,'C'),(0,'F1'),(1,'H'),(0,'V3'),(2,'C'),
       (2,'H'),(1,'V3'),(1,'B'),(2,'V3'),(0,'U'),(0,'V4'),(1,'F0'),(1,'F1'),(2,'B'),
       (1,'U'),(1,'V4'),(2,'F0'),(2,'F1'),(2,'U'),(2,'V4')]
assert sorted(order)==sorted((j,a) for j in range(3) for a in STAGES)
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(p):return json.loads(p.read_bytes())
def publish(p,obj):
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(obj,allow_nan=False,ensure_ascii=True),encoding='utf-8')
    for i in range(80):
        try:tmp.replace(p);return
        except PermissionError:time.sleep(.04)
    tmp.replace(p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def note(*args):print(now(),*args,flush=True)
def verify():
    assert os.environ['USERNAME'].lower()=='local_runner' and root==Path('.')
    assert Path(sys.prefix).resolve()==root/'.venv'
    assert not any(p.is_symlink() or p.is_junction() for p in (base,out,logs,ck,root,*base.parents))
    manifest=read(base/'manifest.json')
    assert sha(root/'requirements-lock.txt')==manifest['requirements']
    for k,h in manifest['files'].items():
        assert sha(base/k)==h,k
    assert not any((out/str(s)).exists() or (ck/str(s)).exists() for s in SEEDS)
    assert not (out/'queue.json').exists()
    assert shutil.disk_usage(root).free>10*2**30

def submit(seed,a):
    note('Starting',seed,a)
    if a in parent:
        src=parent[a]
        step=STAGES[src]*1000000
        ref=read(out/str(seed)/src/'checkpoints.json')[-1]
        for ext,field in [('zip','model'),('pkl','norm')]:
            assert sha(ck/str(seed)/src/f'step-{step}.{ext}')==ref[field]
    cmd=[sys.executable,'-I','-B','-X','utf8','-u',str(base/program(a)/'job.py'),a,str(seed)]
    with (logs/f'{seed}-{a}.log').open('xb') as f:
        return subprocess.Popen(cmd,cwd=root,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,close_fds=True)

def check_probe(seed,a):
    path=out/str(seed)/a/'metrics.jsonl'
    if not path.exists():return
    if path.stat().st_size<100:return
    with path.open(encoding='utf8') as f:
        lines=[f.readline() for i in range(11)]
    if not all(x.endswith('\n') for x in lines):return
    ref=read(out/'probe.json')
    if isinstance(ref,dict):ref=ref['rows']
    rows=[json.loads(x) for x in lines if json.loads(x)['steps']>0][:10]
    fields=['steps','rollout_hash','loss','reward','adam_steps']
    assert len(rows)==len(ref)==10
    return {k:all(r[k]==s[k] for r,s in zip(rows,ref)) for k in fields}
def main():
    import psutil
    verify()
    q=dict(start=now(),pid=os.getpid(),status='running',jobs={},cases={},parallelism=3,
           planned_steps=198000000,check='pending',manifest=sha(base/'manifest.json'))
    active={}; completed={}
    for i,a in order:
        s=SEEDS[i]
        q['jobs'][f'{s}-{a}']=dict(status='waiting',seed=s,stage=a,total=STAGES[a]*1000000)
    jobs=q['jobs']
    def save():
        q['updated']=now()
        publish(out/'queue.json',q)
    def fail(j,reason):
        note('ERROR',j,reason)
        jobs[j].update(status='failed',error=reason,ended=now())
    save()
    while True:
        for j,p in list(active.items()):
            rc=p.poll()
            if rc is None:continue
            active.pop(j)
            row=jobs[j];s,a=row['seed'],row['stage']
            try:
                if rc:raise RuntimeError(f'Exit code {rc}. See logs/p4e16/{j}.log')
                end=read(out/str(s)/a/'state.json')
                assert end['steps']==row['total'],end['steps']
                score=read(out/str(s)/a/'score.json')
                validate(score)
                for ext in ['zip','pkl']:
                    path=ck/str(s)/a/('step-'+str(row['total'])+'.'+ext)
                    assert path.is_file() and path.stat().st_size>0,path
                row.update(ended=now(),walking=score['walking'],hits=score['symptom_n'],status='done')
                if a=='V3':row['eligible']=eligible(score)
                for key in ('initial','common_rollout'):
                    if end.get(key):row[key]=end[key]
                completed[j]=score
                note(j,'finished',row['walking'],'valid walks,',row['hits'],'events')
            except Exception:fail(j,traceback.format_exc()[-800:])
        if q['check']=='pending':
            try:
                probe=check_probe(SEEDS[0],'B')
                if probe:
                    q['parity']=probe;q['check']='matched' if all(probe.values()) else 'mismatch'
                    note('Serial versus concurrent',probe)
            except Exception:
                q['check']='error';note(traceback.format_exc())
        q['capacity_wait']=None
        for j,row in jobs.items():
            if row['status']!='waiting':continue
            s,a=row['seed'],row['stage']
            if a in parent:
                prev=jobs[f'{s}-{parent[a]}']
                if prev['status'] in ('failed','blocked'):
                    row.update(status='blocked',error='Upstream task unavailable');continue
                if prev['status']!='done':continue
                if a in ('U','V4') and not prev['eligible']:
                    row.update(status='ineligible',error='V3 failed required walking or toe baseline screen')
                    note(j,'ineligible source, no replacement seed')
                    continue
            if len(active)>=3:continue
            if psutil.virtual_memory().available<4*2**30 or shutil.disk_usage(root).free<6*2**30:
                q['capacity_wait']='Waiting for 4 GiB free RAM and 6 GiB free disk';continue
            try:
                p=submit(s,a);active[j]=p
                row.update(status='active',pid=p.pid,started=now())
            except Exception:fail(j,traceback.format_exc()[-800:])
        for seed in SEEDS:
            for name,(a,b) in PAIRS.items():
                k=f'{seed}-{name}'
                if k in q['cases']:continue
                x,y=f'{seed}-{a}',f'{seed}-{b}'
                flags={jobs[key]['status'] for key in (x,y)}
                if flags & {'failed','blocked','ineligible'}:
                    v=dict(status='ineligible' if 'ineligible' in flags else 'error',passed=False)
                elif flags=={'done'}:
                    try:
                        assert jobs[x]['initial']==jobs[y]['initial']
                        if name=='Toe':assert jobs[x]['common_rollout']==jobs[y]['common_rollout']
                        v=outcome(name,completed[x],completed[y],completed.get(f'{seed}-V3'))
                    except Exception:v=dict(status='error',error=traceback.format_exc()[-800:],passed=False)
                else:continue
                note(k,v['status'])
                q['cases'][k]=v
                publish(out/str(seed)/(name+'.json'),v)
        if not active and all(row['status']!='waiting' for row in jobs.values()):break
        save()
        time.sleep(1.5)
    q['status']='review' if q['check']!='matched' or any(v['status']=='error' for v in q['cases'].values()) else 'done'
    q['summary']={name:sum(q['cases'][f'{s}-{name}']['passed'] for s in SEEDS) for name in PAIRS}
    q['ended']=now();save()
    publish(out/'results.json',q)
    note('Numerical screens only. Anonymous review pending.',q['summary'])
if __name__=='__main__':main()
