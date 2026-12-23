"""Run up to three fits on Windows. Each has its own process, reset stream and output."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,subprocess,sys,time,traceback,shutil
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from compare import SEEDS, ARMS, TRACK, STEPS, PANELS, validate, outcome
ROOT=BASE.parents[1]
OUT,LOG,CK=[ROOT/f/'p4e18' for f in ('results','logs','checkpoints')]
OLD=ROOT/'results/p4e17'
ORDER=[(710001,'R2'),(720003,'T1'),(810001,'F0'),(810001,'F1'),(710002,'R2'),
       (810002,'F0'),(810002,'F1'),(710003,'R2'),(810003,'F0'),(810003,'F1')]
PRIOR={'Rapid':'R0','Toe':'T0'}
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
    for name,h in read(BASE/'references.json').items():
        assert sha(OLD/name)==h,name
    sources={'Rapid':read(OLD/'source/Rapid/score.json'),'Flight':read(OUT/'source/Flight/score.json')}
    for k,v in sources.items():
        validate(v,PANELS[k])
        assert v['checkpoint']==read(BASE/k.lower()/'source.json')['checkpoint']
    assert sources['Flight']['seed']==610002 and sources['Flight']['stage']=='source'
    assert read(OUT/'diagnosis/Toe730001/summary.json')['exploratory']
    assert shutil.disk_usage(ROOT).free>8*2**30
    controls={}
    scores={}
    for track,stage in PRIOR.items():
        for seed in SEEDS[track]:
            f=OLD/str(seed)/stage
            d=read(f/'state.json')
            v=read(f/'score.json')
            validate(v,PANELS[track],allow_missing=stage=='T0')
            assert d['status']=='done' and v['seed']==seed and v['stage']==stage
            assert d['steps']==v['steps']==(4000000 if stage=='R0' else 8000000)
            assert d['checkpoints'][-1]==v['checkpoint']
            j=f'{seed}-{stage}'
            controls[j]=dict(seed=seed,stage=stage,status='done',origin='p4e17',
                walking=v['walking'],strict=v['strict_walks'],hits=v['symptom_n'],
                initial=d['initial'],rollout=d['common_rollout' if stage=='R0' else 'first_rollout'])
            scores[j]=v
    return sources,controls,scores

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
    validate(score,PANELS[TRACK[t]],allow_missing=t=='T1')
    row.update(ended=now(),status='done',initial=d['initial'],walking=score['walking'],
               hits=score['symptom_n'] if not score.get('unscored') else None,strict=score['strict_walks'])
    row['rollout']=d['first_rollout' if t=='T1' else 'common_rollout']
    return score

def decide(q,scores,source):
    jobs={**q['jobs'],**q['controls']}
    for name,arms in ARMS.items():
        for seed in SEEDS[name]:
            key=f'{seed}-{name}'
            if key in q['cases']:continue
            paired=(PRIOR[name],)+arms if name in PRIOR else arms
            ids=[f'{seed}-{arm}' for arm in paired]
            rows=[jobs[i] for i in ids]
            states={x['status'] for x in rows}
            if states & {'waiting','running'}:continue
            if states!={'done'}:
                v=dict(status='error',passed=False,reason='Technical failure')
            else:
                try:
                    assert rows[0]['initial']==rows[1]['initial'], 'Different initial parameters'
                    assert rows[0]['rollout']==rows[1]['rollout'], 'Different initial rollout'
                    v=outcome(name,*(scores[i] for i in ids),source=source.get(name))
                    v['arms']=ids
                except Exception:
                    v=dict(status='error',passed=False,error=traceback.format_exc()[-1200:])
                    log(v['error'])
            q['cases'][key]=v
            publish(OUT/str(seed)/(name+'.json'),v)
            log(key,v['status'])

def next_job(jobs):
    return next((j for j,row in jobs.items() if row['status']=='waiting'),None)

def main():
    import psutil
    source,controls,scores=verify()
    jobs={f'{s}-{t}':dict(seed=s,stage=t,total=STEPS[t],status='waiting') for s,t in ORDER}
    q=dict(start=now(),status='running',pid=os.getpid(),parallelism=3,planned_steps=sum(j['total'] for j in jobs.values()),
           jobs=jobs,cases={},manifest=sha(BASE/'manifest.json'),controls=controls,source_walks={k:v['walking'] for k,v in source.items()})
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
                if rc:raise RuntimeError(f'Exit {rc}. Check logs/p4e18/{j}.log')
                scores[j]=final_score(jobs[j])
                log(j,'completed',jobs[j]['walking'],'walking',jobs[j]['hits'],'events')
            except Exception:fail(j,traceback.format_exc()[-1400:])
        decide(q,scores,source)
        q.pop('capacity_wait',None)
        while len(active)<3:
            j=next_job(jobs)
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
    decide(q,scores,source)
    assert len(q['cases'])==7
    q['summary']={name:sum(q['cases'][f'{s}-{name}']['passed'] for s in seeds) for name,seeds in SEEDS.items()}
    q['status']='review' if any(x['status']=='error' for x in q['cases'].values()) else 'done'
    q['actual_steps']=sum(j['total'] for j in jobs.values() if j['status']=='done')
    q['ended']=now()
    save()
    publish(OUT/'results.json',q)
    log(q['status'],q['summary'],'Development comparisons only. Anonymous review pending.')
if __name__=='__main__':main()
