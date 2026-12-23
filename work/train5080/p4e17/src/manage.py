"""Run up to three fits on Windows. Each has its own process, reset stream and output."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,subprocess,sys,time,traceback,shutil
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from compare import SEEDS, ARMS, TRACK, STEPS, PANELS, validate, outcome, qualifies_flight
ROOT=BASE.parents[1]
OUT,LOG,CK=[ROOT/f/'p4e17' for f in ('results','logs','checkpoints')]
ORDER=[(710001,'R0'),(720001,'T0'),(730001,'F0'),(710001,'R1'),
       (730002,'F0'),(720002,'T0'),(710002,'R0'),(730003,'F0'),
       (710002,'R1'),(720003,'T0'),(710003,'R0'),(710003,'R1')]
GATED=[(s,'F1') for s in SEEDS['Flight']]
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
    source=read(OUT/'source/Rapid/score.json')
    validate(source,PANELS['Rapid'])
    assert source['walking']>=16 and 10*source['symptom_n']>=3*source['walking']
    assert source['checkpoint']==read(BASE/'rapid/source.json')['checkpoint']
    assert read(OUT/'diagnosis/Flight/summary.json')['status']=='done'
    assert shutil.disk_usage(ROOT).free>8*2**30
    return source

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
    validate(score,PANELS[TRACK[t]],allow_missing=t=='T0')
    row.update(ended=now(),status='done',initial=d['initial'],walking=score['walking'],
               hits=score['symptom_n'] if not score.get('unscored') else None,strict=score['strict_walks'])
    if TRACK[t]=='Rapid':row['common_rollout']=d['common_rollout']
    if t=='F0':row['eligible']=qualifies_flight(score)
    return score

def decide(q,scores,source):
    jobs=q['jobs']
    for name,arms in ARMS.items():
        for seed in SEEDS[name]:
            key=f'{seed}-{name}'
            if key in q['cases']:continue
            ids=[f'{seed}-{arm}' for arm in arms]
            rows=[jobs[i] for i in ids]
            if name=='Flight' and rows[1]['status']=='waiting':
                ref=rows[0]
                if ref['status']=='failed':
                    rows[1].update(status='blocked',reason='F0 technical failure')
                elif ref['status']=='done' and not ref['eligible']:
                    rows[1].update(status='ineligible',reason='F0 walking or mean unsupported time below minimum')
            states={x['status'] for x in rows}
            if states & {'waiting','running'}:continue
            if 'ineligible' in states:
                v=dict(status='ineligible',passed=False,reason=rows[1]['reason'],
                       baseline_mean=scores[ids[0]]['unloaded'],baseline_walks=rows[0]['walking'])
            elif states!={'done'}:
                v=dict(status='error',passed=False,reason='Technical failure')
            else:
                try:
                    assert len({x['initial'] for x in rows})==1
                    if name=='Rapid':assert rows[0]['common_rollout']==rows[1]['common_rollout']
                    v=outcome(name,*(scores[i] for i in ids),source=source)
                except Exception:
                    v=dict(status='error',passed=False,error=traceback.format_exc()[-1200:])
                    log(v['error'])
            q['cases'][key]=v
            publish(OUT/str(seed)/(name+'.json'),v)
            log(key,v['status'])

def next_job(jobs):
    for s,t in GATED+ORDER:
        key=f'{s}-{t}'
        if jobs[key]['status']!='waiting':continue
        if t=='F1' and not jobs[f'{s}-F0'].get('eligible'):continue
        return key

def main():
    import psutil
    source=verify()
    jobs={f'{s}-{t}':dict(seed=s,stage=t,total=STEPS[t],status='waiting') for s,t in ORDER+GATED}
    q=dict(start=now(),status='running',pid=os.getpid(),parallelism=3,planned_steps=sum(j['total'] for j in jobs.values()),
           jobs=jobs,cases={},manifest=sha(BASE/'manifest.json'),source_walks=source['walking'],source_events=source['symptom_n'])
    active={}
    scores={}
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
                if rc:raise RuntimeError(f'Exit {rc}. Check logs/p4e17/{j}.log')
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
    assert len(q['cases'])==9
    q['summary']={name:sum(q['cases'][f'{s}-{name}']['passed'] for s in seeds) for name,seeds in SEEDS.items()}
    q['status']='review' if any(x['status']=='error' for x in q['cases'].values()) else 'done'
    q['actual_steps']=sum(j['total'] for j in jobs.values() if j['status']=='done')
    q['ended']=now()
    save()
    publish(OUT/'results.json',q)
    log(q['status'],q['summary'],'Toe screens only. Anonymous review pending.')
if __name__=='__main__':main()
