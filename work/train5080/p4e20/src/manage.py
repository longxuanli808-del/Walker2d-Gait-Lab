"""4E.20 development. Run up to three fits on Windows. Each has its own process, reset stream and output."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,subprocess,sys,time,traceback,shutil
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))

from analyze import endpoint
ROOT=BASE.parents[1]
OUT,LOG,CK=[ROOT/f/'p4e20' for f in ('results','logs','checkpoints')]
ORDER=[(830001,'F1'),(840001,'T0'),(830002,'F1'),(830003,'F1'),(841001,'T0'),(842001,'T0')]
TRACK={'T0':'toe','F1':'flight'}
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def log(*args):print(now(),*args,flush=True)
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def publish(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.writing')
    tmp.write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    for i in range(45):
        try:
            tmp.replace(p)
            return
        except PermissionError:
            if i==44:raise
            time.sleep(.04)

def verify():
    assert ROOT==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
    assert Path(sys.prefix).resolve()==ROOT/'.venv'
    assert not (OUT/'queue.json').exists()
    for path in (BASE,OUT,LOG,CK):
        assert not any(p.is_symlink() or p.is_junction() for p in (path,*path.parents))
    for s,_ in ORDER:
        assert not (OUT/str(s)).exists() and not (CK/str(s)).exists()
    manifest=read(BASE/'manifest.json')
    assert sha(ROOT/'requirements-lock.txt')==manifest['requirements']
    for name,h in manifest['files'].items():assert sha(BASE/name)==h,name

    audit=OUT/'audit'
    index=read(audit/'index.json')
    assert sha(audit/'index.json')==sha(BASE/'History-index.json')
    for name,h in index['files'].items():assert sha(audit/name)==h,name
    for name,h in index['methods'].items():
        f=BASE/name
        if not f.exists():f=BASE/'flight'/name
        assert sha(f)==h
    for name in ('measures.py','stride.py','detector.py','rules.json','heel.py'):
        assert sha(BASE/'toe'/name)==sha(BASE/'flight'/name)==index['methods'][name]
    assert shutil.disk_usage(ROOT).free>8*2**30
    starts=set()
    for seed,stage in ORDER:
        first=830001+(seed-830001)*1000 if stage=='F1' else seed
        block=set(range(first,first+128))
        assert not (block & starts)
        starts.update(block)
        if stage=='F1':
            pair=read(BASE/'flight/paired.json')[str(seed)]
            for arm in ('F0','F1'):
                prior=ROOT/f'results/p4e19/{seed}/{arm}'
                s=read(prior/'state.json')
                assert all(s[k]==h for k,h in pair.items())
                assert s['status']=='done' and s['steps']==8000000
                assert sha(prior/'trajectories.npz')==read(prior/'trajectories.json')['sha256']
    return read(audit/'controls.json')
def submit(s,t):
    cmd=[sys.executable,'-I','-B','-X','utf8','-u',str(BASE/TRACK[t].lower()/'job.py'),t,str(s)]
    with (LOG/f'{s}-{t}.log').open('xb') as f:
        return subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,close_fds=True)

def final_score(row):
    s,t=row['seed'],row['stage']
    dest=OUT/str(s)/t
    d=read(dest/'state.json')
    assert d['steps']==row['total'] and d['status']=='done'
    ref=read(dest/'checkpoints.json')[-1]
    assert ref['steps']==row['total']
    for ext,k in [('zip','model'),('pkl','norm')]:
        assert sha(CK/str(s)/t/f"step-{row['total']}.{ext}")==ref[k]
    score=read(dest/'score.json')
    assert score['checkpoint']==ref and score['stage']==t and score['seed']==s

    assert score['trace_sha256']==sha(dest/'trajectories.npz')
    cfg=read(dest/'config.json')
    assert cfg['seed']==s and cfg['steps']==8000000 and cfg['envs']==128 and cfg['restart_at']==2000000
    assert cfg['lr']==.0003 and cfg['batch_size']==256 and cfg['epochs']==10
    assert d['iterations']==1252
    if t=='F1':
        assert cfg['ramp_steps']==2000000
        for k,h in read(BASE/'flight/paired.json')[str(s)].items():assert d[k]==h
    row.update(ended=now(),status='done',initial=d['initial'],walking=score['walking'],hits=score['symptom_n'])
    return score

def main():
    import psutil
    controls=verify()
    if sys.argv[1:]==['--check']:
        print('Six jobs verified. Archive and scoring hashes match. No training started.')
        return
    assert not sys.argv[1:]
    jobs={f'{s}-{t}':dict(seed=s,stage=t,total=8000000,status='waiting') for s,t in ORDER}
    q=dict(start=now(),status='running',pid=os.getpid(),parallelism=3,planned_steps=48000000,
           jobs=jobs,cases={},manifest=sha(BASE/'manifest.json'),min_free_ram_gib=psutil.virtual_memory().available/2**30)
    active={}
    def save():
        q['updated']=now()
        publish(OUT/'queue.json',q)
    def fail(j,msg):
        jobs[j].update(status='failed',error=msg,ended=now())
        log(j,'failed',msg)
    save()
    while True:
        for j,p in list(active.items()):
            rc=p.poll()
            if rc is None:continue
            del active[j]
            try:
                if rc:raise RuntimeError(f'Exit {rc}. Check logs/p4e20/{j}.log')

                row=jobs[j]
                score=final_score(row)
                decision=endpoint(row['stage'],row['seed'],score,controls)
                row['result']=decision['result']
                q['cases'][j]=decision
                publish(OUT/str(row['seed'])/'decision.json',decision)
                log(j,'completed',row['result'])
            except Exception:fail(j,traceback.format_exc()[-1400:])
        q['min_free_ram_gib']=min(q['min_free_ram_gib'],psutil.virtual_memory().available/2**30)
        q.pop('capacity_wait',None)
        while len(active)<3:
            j=next((k for k,x in jobs.items() if x['status']=='waiting'),None)
            if j is None:break
            if psutil.virtual_memory().available<4*2**30 or shutil.disk_usage(ROOT).free<4*2**30:
                q['capacity_wait']='Waiting for available RAM or disk space'
                break
            row=jobs[j]
            try:
                proc=submit(row['seed'],row['stage'])
                active[j]=proc
                row.update(status='running',started=now(),pid=proc.pid)
                log(j,'started',proc.pid)
            except Exception:fail(j,traceback.format_exc()[-1400:])
        save()
        if not active and not any(r['status']=='waiting' for r in jobs.values()):break
        time.sleep(2)

    q['status']='done' if len(q['cases'])==6 else 'review'
    q['actual_steps']=sum(j['total'] for j in jobs.values() if j['status']=='done')
    q['ended']=now()
    save()
    publish(OUT/'results.json',q)
    log(q['status'],q['actual_steps'],'Development comparisons only. Anonymous review pending.')
if __name__=='__main__':main()
