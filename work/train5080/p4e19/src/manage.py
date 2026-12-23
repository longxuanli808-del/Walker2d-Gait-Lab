"""Run up to three fits on Windows. Each has its own process, reset stream and output."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,subprocess,sys,time,traceback,shutil
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from compare import SEEDS, ARMS, TRACK, STEPS, PANELS, prepare, outcome
ROOT=BASE.parents[1]
OUT,LOG,CK=[ROOT/f/'p4e19' for f in ('results','logs','checkpoints')]
OLD=ROOT/'results/p4e17'
ORDER=[(710002,'R3'),(730001,'T1'),(830001,'F0'),(830001,'F1'),
       (820001,'T0'),(710003,'R3'),(830002,'F0'),(830002,'F1'),
       (710001,'R3'),(830003,'F0'),(830003,'F1'),(820001,'T1')]
GATE='820001-T1'
PRIOR=[(s,'R0') for s in SEEDS['Rapid']]+[(730001,'T0')]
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
        assert sha(ROOT/'results'/name)==h,name
    assert shutil.disk_usage(ROOT).free>8*2**30
    sys.path.insert(0,str(BASE/'rapid'))
    from secondary import attach_toe
    inp=OLD/'source/Rapid'
    ref=prepare('Rapid',read(inp/'score.json'))
    assert ref['checkpoint']==read(BASE/'rapid/source.json')['checkpoint']
    sources={'Rapid':attach_toe(ref,inp)}
    controls={}
    scores={}
    for seed,stage in PRIOR:
        arm='F0' if stage=='T0' else stage
        f=OLD/str(seed)/arm
        d=read(f/'state.json')
        cfg=read(f/'config.json')
        if stage=='T0':
            base=ROOT/'results/p4e18/diagnosis/Toe730001'
            v=read(base/'endpoint/score.json')
            v['dev']=read(base/'dev/score.json')
            assert v['checkpoint']==v['dev']['checkpoint']==read(f/'score.json')['checkpoint']
            assert cfg['reset_base']==730001 and cfg['reward_sha256']==sha(BASE/'toe/base_reward.py')
            prepare('Toe',v)
            assert v['both_panels']
        else:
            v=attach_toe(prepare('Rapid',read(f/'score.json')),f)
        assert d['status']=='done' and v['seed']==seed and v['stage']==arm
        assert d['steps']==v['steps']==(4000000 if stage=='R0' else 8000000)
        assert d['checkpoints'][-1]==v['checkpoint']
        j=f'{seed}-{stage}'
        controls[j]=dict(seed=seed,stage=stage,status='done',origin=f'p4e17/{seed}/{arm}',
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
    prepare(TRACK[t],score,fresh=True)
    cfg=read(dest/'config.json')
    assert cfg['seed']==s and cfg['steps']==row['total'] and cfg['envs']==128
    if t.startswith('F'):
        assert cfg['reset_base']==d['reset_base']==830001+1000*(s-830001)
        assert cfg['restart_at']==2000000 and cfg['lr']==.0003
    if t=='T0':row['eligible']=score['both_panels']
    row.update(ended=now(),status='done',initial=d['initial'],walking=score['walking'],
               hits=score['symptom_n'] if not score.get('unscored') else None,strict=score['strict_walks'])
    row['rollout']=d['first_rollout' if t.startswith('T') else 'common_rollout']
    return score

def decide(q,scores,source):
    jobs={**q['jobs'],**q['controls']}
    gate=jobs[GATE]
    base=jobs['820001-T0']
    if gate['status']=='waiting':
        if base['status']=='failed':
            gate.update(status='blocked',reason='Training error in T0')
        elif base['status']=='done' and not base['eligible']:
            gate.update(status='ineligible',reason='T0 did not qualify on both panels')
    for name,arms in ARMS.items():
        for seed in SEEDS[name]:
            key=f'{seed}-{name}'
            if key in q['cases']:continue
            ids=[f'{seed}-{arm}' for arm in arms]
            rows=[jobs[i] for i in ids]
            states={x['status'] for x in rows}
            if states & {'waiting','running'}:continue
            if 'ineligible' in states:
                ctrl=scores[ids[0]]
                panels=[ctrl,ctrl['dev']]
                walks_ok=all(x['walking']>=16 for x in panels)
                reason='gait failed' if not walks_ok else ('unscored' if any(x['unscored'] for x in panels) else 'no baseline')
                v=dict(status=reason,walking_status='pending' if walks_ok else 'fail',passed=False,
                       target_text='T1 skipped',secondary_text='-',reason=rows[1]['reason'],
                       screened=[{k:x[k] for k in ('walking','symptom_n','unscored','eligible')} for x in panels])
            elif states!={'done'}:
                v=dict(status='error',walking_status='error',passed=False,reason='Technical failure')
            else:
                try:
                    assert rows[0]['initial']==rows[1]['initial'], 'Different initial parameters'
                    assert rows[0]['rollout']==rows[1]['rollout'], 'Different initial rollout'
                    v=outcome(name,*(scores[i] for i in ids),source=source.get(name))
                except Exception:
                    v=dict(status='error',walking_status='error',passed=False,error=traceback.format_exc()[-1200:])
                    log(v['error'])
            v.update(arms=ids,track=name,seed=seed)
            q['cases'][key]=v
            publish(OUT/str(seed)/(name+'.json'),v)
            log(key,v['status'],v.get('target_text',''))

def next_job(jobs):
    for j,row in jobs.items():
        if row['status']!='waiting':continue
        if j==GATE and not jobs['820001-T0'].get('eligible'):continue
        return j
    return None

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
                if rc:raise RuntimeError(f'Exit {rc}. Check logs/p4e19/{j}.log')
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
        decide(q,scores,source)
        save()
        if not active and not any(r['status']=='waiting' for r in jobs.values()):break
        time.sleep(2)
    decide(q,scores,source)
    assert len(q['cases'])==8
    q['summary']={name:sum(q['cases'][f'{s}-{name}']['passed'] for s in seeds) for name,seeds in SEEDS.items()}
    q['status']='review' if any(x['status']=='error' for x in q['cases'].values()) else 'done'
    q['actual_steps']=sum(j['total'] for j in jobs.values() if j['status']=='done')
    q['ended']=now()
    save()
    publish(OUT/'results.json',q)
    log(q['status'],q['summary'],'Development comparisons only. Anonymous review pending.')
if __name__=='__main__':main()
