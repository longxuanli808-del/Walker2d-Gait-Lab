"""Checkpointed paired Walker2d replication under the dedicated training account."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,subprocess,sys,time,traceback,shutil
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from plan import SEEDS,ARMS,ORDER,TRACK,STEPS,PANELS,prepare,assess,checks
ROOT=BASE.parents[1]
OUT,LOG,CK=[ROOT/f/'p4e22' for f in ('results','logs','checkpoints')]
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def log(*args):print(now(),*args,flush=True)
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def publish(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.writing')
    tmp.write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    for i in range(50):
        try:
            tmp.replace(p)
            return
        except PermissionError:
            if i==49:raise
            time.sleep(.04)

def verify():
    checks()
    assert ROOT==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
    assert Path(sys.prefix).resolve()==ROOT/'.venv'
    assert not (OUT/'queue.json').exists() and not (OUT/'source').exists()
    for path in (BASE,OUT,LOG,CK):
        assert not any(p.is_symlink() or p.is_junction() for p in (path,*path.parents))
    for s,_ in ORDER:
        assert not (OUT/str(s)).exists() and not (CK/str(s)).exists()
    manifest=read(BASE/'manifest.json')
    assert sha(ROOT/'requirements-lock.txt')==manifest['requirements']
    for name,h in manifest['files'].items():assert sha(BASE/name)==h,name
    for name in ('measures.py','stride.py','detector.py','rules.json','heel.py'):
        expected=sha(ROOT/'training/p4e20/toe'/name)
        for directory in ('rapid','flight','toe'):
            assert sha(BASE/directory/name)==expected,(directory,name)
    assert sha(BASE/'compare19.py')==sha(ROOT/'training/p4e20/compare19.py')
    for name,old in [('rapid/v3.py','p4e19'),('rapid/placement.py','p4e19'),('rapid/gait_reward.py','p4e17'),
                     ('toe/toe_reward.py','p4e21'),('toe/base_reward.py','p4e20'),('flight/gait_reward.py','p4e20')]:
        assert sha(BASE/name)==sha(ROOT/'training'/old/name),name
    assert sha(BASE/'flight/base_reward.py')==sha(BASE/'toe/base_reward.py')
    assert shutil.disk_usage(ROOT).free>8*2**30
    return sha(BASE/'manifest.json')

def source_check():
    subprocess.run([sys.executable,'-I','-B','-X','utf8','-u',str(BASE/'rapid/job.py'),'--source'],
                   cwd=ROOT,check=True,timeout=180)
    folder=OUT/'source/Rapid'
    a=read(folder/'score.json')
    assert a['checkpoint']==read(BASE/'rapid/source.json')['checkpoint']
    assert sha(folder/'trajectories.npz')==a['trace_sha256']
    return prepare('Rapid',a)

def submit(s,t):
    cmd=[sys.executable,'-I','-B','-X','utf8','-u',str(BASE/TRACK[t].lower()/'job.py'),t,str(s)]
    with (LOG/f'{s}-{t}.log').open('xb') as f:
        return subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,close_fds=True)

def final_score(row):
    s,t=row['seed'],row['stage']
    name=TRACK[t]
    dest=OUT/str(s)/t
    state=read(dest/'state.json')
    assert state['steps']==row['total'] and state['status']=='done'
    ref=read(dest/'checkpoints.json')[-1]
    assert ref['steps']==row['total']
    for ext,k in [('zip','model'),('pkl','norm')]:
        assert sha(CK/str(s)/t/f"step-{row['total']}.{ext}")==ref[k]
    score=read(dest/'score.json')
    assert score['checkpoint']==ref and score['stage']==t and score['seed']==s
    assert sha(dest/'trajectories.npz')==score['trace_sha256']
    prepare(name,score)
    cfg=read(dest/'config.json')
    assert cfg['seed']==s and cfg['steps']==row['total'] and cfg['envs']==128
    assert cfg['split']=='validation' and cfg['eval_starts']==list(PANELS[name])
    assert cfg['reset_base']==s and cfg['batch_size']==256 and cfg['epochs']==10
    assert state['iterations']==313*(row['total']//2000000)
    if name=='Rapid':
        assert cfg['lr']==.000075 and state['initial']==read(OUT/'source/Rapid/config.json')['initial']
    else:
        assert cfg['lr']==.0003 and cfg['restart_at']==2000000
        assert state['restart_weights']==state['checkpoints'][1]['weights']
    if t=='T0':row['eligible']=score['eligible']
    row['rollout']=state['first_rollout' if name=='Toe' else 'common_rollout']
    row.update(ended=now(),status='done',initial=state['initial'],walking=score['walking'],
               hits=score['symptom_n'] if not score.get('unscored') else None,strict=score['strict_walks'])
    return score

def decide(q,scores,source):
    jobs=q['jobs']
    for s in SEEDS['Toe']:
        base=jobs[f'{s}-T0']
        rep=jobs[f'{s}-T1']
        if rep['status']=='waiting':
            if base['status']=='failed':
                rep.update(status='blocked',reason='Control execution failed')
            elif base['status']=='done' and not base['eligible']:
                rep.update(status='ineligible',reason='Control did not qualify')
    for name,arms in ARMS.items():
        for s in SEEDS[name]:
            key=f'{s}-{name}'
            if key in q['cases']:continue
            a,b=[f'{s}-{t}' for t in arms]
            u,v=jobs[a],jobs[b]
            states={u['status'],v['status']}
            if states & {'waiting','running'}:continue
            try:
                if 'ineligible' in states:
                    result=assess(name,scores[a],None,source)
                elif states=={'done'}:
                    assert u['initial']==v['initial'], 'Initial policy mismatch'
                    assert u['rollout']==v['rollout'], 'Rollout mismatch'
                    result=assess(name,scores[a],scores[b],source)
                else:raise RuntimeError('Check execution logs for '+key)
            except Exception:
                result=dict(status='error',walks=[u.get('walking'),v.get('walking')],passed=False,
                       target_text='unavailable',secondary_text='-',error=traceback.format_exc()[-1300:])
                log(result['error'])
            result.update(arms=[a,b],track=name,seed=s)
            q['cases'][key]=result
            publish(OUT/str(s)/(name+'.json'),result)
            log(key,result['status'],result['target_text'])
def next_job(jobs):
    for j,x in jobs.items():
        if x['status']!='waiting':continue
        if x['stage']=='T1' and not jobs[str(x['seed'])+'-T0'].get('eligible'):continue
        return j
    return None
def main():
    import psutil
    pin=verify()
    if sys.argv[1:]==['--check']:
        log('Plan and historical reward hashes passed. No validation data collected.')
        return
    assert not sys.argv[1:]
    publish(OUT/'lock.json',dict(time=now(),manifest=pin,protocol=sha(BASE/'Protocol.md'),seeds=SEEDS,
        starts={k:list(v) for k,v in PANELS.items()},order=ORDER,max_steps=120000000,required=3))
    source=source_check()
    jobs={f'{s}-{t}':dict(seed=s,stage=t,total=STEPS[t],status='waiting') for s,t in ORDER}
    q=dict(start=now(),status='running',pid=os.getpid(),parallelism=3,planned_steps=sum(j['total'] for j in jobs.values()),
           jobs=jobs,cases={},manifest=pin,source_walks={'Rapid':source['walking']},min_free_ram_gib=psutil.virtual_memory().available/2**30)
    scores={}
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
                if rc:raise RuntimeError(f'Exit {rc}. Check logs/p4e22/{j}.log')
                scores[j]=final_score(jobs[j])
                log(j,'completed',jobs[j]['walking'],'walking',jobs[j]['hits'],'events')
            except Exception:fail(j,traceback.format_exc()[-1400:])
        decide(q,scores,source)
        q['min_free_ram_gib']=min(q['min_free_ram_gib'],psutil.virtual_memory().available/2**30)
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
    assert len(q['cases'])==9
    q['summary']={name:sum(q['cases'][f'{s}-{name}']['passed'] for s in seeds) for name,seeds in SEEDS.items()}
    q['status']='review' if any(x['status']=='error' for x in q['cases'].values()) else 'done'
    q['actual_steps']=sum(j['total'] for j in jobs.values() if j['status']=='done')
    q['ended']=now()
    save()
    publish(OUT/'results.json',q)
    log(q['status'],q['summary'],'Numerical review only. No further training.')
if __name__=='__main__':main()
