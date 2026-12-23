"""One persistent Windows supervisor for development followed by locked replication."""
import os,sys,time,traceback,subprocess,shutil,hashlib,json,importlib
from pathlib import Path
from datetime import datetime,timezone
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import psutil
from experiment import HERE,ROOT,sha,read,environment,validate,STEPS,START,SEEDS,NAMES,design,select,TRACK,ARMS
from compare19 import compare,score_panel
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def log(*a):print(now(),*a,flush=True)
def safe(f):
    assert f.is_relative_to(ROOT) and '..' not in f.parts and not any(x.is_symlink() or x.is_junction() for x in (f,*f.parents))
    return f
def save(f,d):
    safe(f)
    tmp=safe(f.with_suffix(f.suffix+'.tmp'))
    tmp.write_text(json.dumps(d,indent=1,allow_nan=False)+'\n',encoding='utf8')
    for i in range(25):
        try:tmp.replace(f);return
        except PermissionError:
            if i==24:raise
            time.sleep(.04)
def paths(n):return [safe(ROOT/k/('p4e'+str(n))) for k in ('results','logs','checkpoints')]
def check():
    environment()
    validate()
    assert read(ROOT/'results/p4e23/results.json')['completed']==56
    assert read(ROOT/'results/p4e22/results.json')['status']=='done'
    assert psutil.virtual_memory().available>7*2**30 and shutil.disk_usage(ROOT).free>8*2**30
    for n in [24,25]:
        for f in paths(n):
            f.mkdir(exist_ok=True)
            if f.parent.name!='logs':assert not any(f.iterdir()),f
        assert not (paths(n)[1]/'queue.log').exists()
    # Identify conflicts with archived training blocks and test starts before launch.
    new=set()
    for ph,v in SEEDS.items():
        for k,ss in v.items():
            for s in ss:new.update(range(s,s+128))
            new.update(range(START[ph][k],START[ph][k]+20))
    count=0
    for pattern in ('config.json','trajectories.json'):
        for f in (ROOT/'results').rglob(pattern):
            if not f.is_file():continue
            j=read(safe(f))
            if not isinstance(j,dict):continue
            count+=1
            for key in ('seed','train_seed','reset_base','reset_seed_base','env_seed_start'):
                s=j.get(key)
                if isinstance(s,int):assert not new.intersection(range(s,s+128)),f
            for key in ('starts','eval_starts'):
                ss=j.get(key)
                if isinstance(ss,list):assert not new.intersection(s for s in ss if isinstance(s,int)),f
    log('Checked historical records',count)
    for n,ch in [(24,None),(25,{'Rapid':'RB','Flight':'F2'}),(25,{'Rapid':'R0','Flight':'F1'})]:
        jobs,contrasts=design(n,ch)
        assert set(jobs)=={k for pair in contrasts.values() for k in pair}
        for a,b in contrasts.values():
            assert jobs[a]['track']==jobs[b]['track'] and jobs[a]['seed']==jobs[b]['seed']
    log('Plan and eligibility checks passed')
def evaluate(n,j):
    d,_,c=paths(n)
    arm,seed,k=j['stage'],j['seed'],j['track']
    sub=Path(str(seed))/arm
    folder=safe(d/sub)
    s=read(folder/'state.json')
    cfg=read(folder/'config.json')
    assert s['steps']==j['total']==cfg['steps']==STEPS[n] and s['status']=='done'
    assert s['seed']==cfg['seed']==cfg['reset_base']==seed and s['stage']==arm==cfg['group']
    assert cfg['reward_arm']==ARMS[arm][0] and cfg['reward_sha256']==sha(HERE/ARMS[arm][1])
    assert cfg['split']==('validation' if n==25 else 'development')
    assert cfg['envs']==128 and cfg['batch_size']==256 and cfg['epochs']==10 and cfg['lr']==.0003
    cps=read(folder/'checkpoints.json')
    assert s['checkpoints']==cps and s['initial']==cps[0]['weights'] and s['restart_weights']==cps[1]['weights']
    assert [cp['steps'] for cp in cps]==list(range(0,STEPS[n]+1,2000000))
    for cp in cps:
        for ext,tag in [('zip','model'),('pkl','norm')]:
            assert sha(safe(c/sub/f"step-{cp['steps']}.{ext}"))==cp[tag]
    logs=(folder/'metrics.jsonl').read_bytes().splitlines()
    assert len(logs)==s['iterations']==313*(STEPS[n]//2000000)
    steps=updates=0
    for i,line in enumerate(logs,1):
        t=json.loads(line)
        m=3200 if i%313==0 else 6400
        steps+=m;updates+=10*((m+255)//256)
        assert (i,steps,updates)==(t['iterations'],t['steps'],t['adam_steps'])
        assert t['last_step_support_scale']==(min(1.,(steps-128)/2000000) if arm in ('F1','F2','T2') else 0.)
    assert updates==s['adam_steps'] and steps==STEPS[n]
    panel=range(START[n][k],START[n][k]+20)
    meta=read(folder/'trajectories.json')
    raw=folder/'trajectories.npz'
    score=read(folder/'score.json')
    assert meta['stage']==score['stage']==arm and meta['train_seed']==score['seed']==seed
    assert score['checkpoint']==cps[-1]==meta['checkpoint']
    assert cfg['eval_starts']==meta['starts']==list(panel)
    assert sha(raw)==meta['sha256']==score['trace_sha256']
    evaluator=importlib.import_module(k.lower()+'_eval')
    evaluator.STARTS=panel
    recomputed=evaluator.summarize(meta,raw)
    for key,value in recomputed.items():assert score[key]==value,(key,arm,seed)
    score_panel(k,score,panel,True)
    j.update(status='done',ended=now(),walking=score['walking'],hits=score['symptom_n'],strict=score['strict_walks'],
            initial=s['initial'],rollout=s['common_rollout'],iterations=s['iterations'],trace=score['trace_sha256'])
    return score
def pair(q,scores):
    for key,ids in q['contrasts'].items():
        if key in q['cases'] or not all(i in scores for i in ids):continue
        a,b=(q['jobs'][i] for i in ids)
        assert a['initial']==b['initial'] and a['rollout']==b['rollout']
        track=a['track']
        case=compare(track,scores[ids[0]],scores[ids[1]])
        case.update(track=track,seed=a['seed'],arms=ids)
        q['cases'][key]=case
        log(key,case['status'],case['target_text'])
def report(n,q):
    lines=[f'# Walker2d · Phase 4E.{n} · '+('Independent replication' if n==25 else 'Development screen'),'',
    f"Completed {len(q['jobs'])} fits and {q['actual_steps']:,} transitions in {datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])}. The numerical audit checked every saved model and normalization hash, optimizer totals, initial weights, first rollout, and endpoint trajectory scores.",'',
    'Both arms require 16 valid walks in 20 starts and at least ten matched starts within 0.20 m/s. The target is the number of affected walks among matches for Rapid and Toe and the mean unsupported fraction for Flight. Other behaviors are reported separately.','',
    '| Seed | Track | Comparison | Walks /20 | Pairs | Target | Decision |','|---:|---|---|---:|---:|---:|---|']
    for v in q['cases'].values():
        arms=' → '.join(x.split('-')[1] for x in v['arms'])
        lines.append(f"| {v['seed']} | {v['track']} | {arms} | {v['walks'][0]} → {v['walks'][1]} | {v['matched']} | {v['target_text']} | {v['status']} |")
    if n==24:
        a=q['selection']
        lines+=['','## Locked choices','',f"Rapid uses {a['Rapid']} and R3. Toe uses T0 and T2. Flight uses F0 and {a['Flight']}. All screening fits remain visible. The selected contrasts proceed to fresh seeds even when screening is inconclusive. Selection is not evidence of success."]
    else:
        lines+=['','## Numerical decision','']
        for k,m in q['summary'].items():
            lines.append(f"- {k} passed {m}/3. "+('Cleared.' if m==3 else 'Did not clear.'))
    lines+=['','[Run lock](lock.json) · [All comparisons and secondary measures](results.json) · [Protocol](../../training/p4e24/Protocol.md)','',
            'This run stops at numerical assessment. Independent video review and later recurrence tests remain separate.','']
    return '\n'.join(lines)
def stage(n,ch=None):
    environment()
    d,l,c=paths(n)
    assert not any(d.iterdir()) and not any(c.iterdir())
    jobs,comparisons=design(n,ch)
    lock=dict(phase=n,manifest=sha(HERE/'manifest.json'),protocol=sha(HERE/'Protocol.md'),time=now(),seeds=SEEDS[n],
         starts={k:list(range(b,b+20)) for k,b in START[n].items()},order=list(jobs),contrasts=comparisons,selection=ch,
         steps=STEPS[n],required=3 if n==25 else None)
    if n==25:
        lock['screen']=sha(paths(24)[0]/'results.json')
        assert ch==select(read(paths(24)[0]/'results.json'))
    save(d/'lock.json',lock)
    q=dict(phase=n,pid=os.getpid(),status='running',start=now(),manifest=lock['manifest'],jobs=jobs,cases={},contrasts=comparisons,
           parallelism=3,planned_steps=STEPS[n]*len(jobs),min_free_ram_gib=psutil.virtual_memory().available/2**30)
    active={};scores={}
    def publish():
        q['updated']=now()
        save(d/'queue.json',q)
    publish()
    log('Start phase',n)
    while True:
        for key,proc in list(active.items()):
            if proc.poll() is None:continue
            del active[key]
            row=jobs[key]
            try:
                if proc.returncode:raise RuntimeError(f'Exit {proc.returncode}. Check {key}.log')
                scores[key]=evaluate(n,row)
                log('Completed',key,row['walking'],'walks',row['hits'],'events')
            except Exception:
                row.update(status='failed',error=traceback.format_exc(),ended=now())
                log(row['error'])
        pair(q,scores)
        q['min_free_ram_gib']=min(q['min_free_ram_gib'],psutil.virtual_memory().available/2**30)
        q.pop('capacity_wait',None)
        while len(active)<3:
            key=next((k for k,j in jobs.items() if j['status']=='waiting'),None)
            if key is None:break
            if psutil.virtual_memory().available<4*2**30 or shutil.disk_usage(ROOT).free<5*2**30:
                q['capacity_wait']='Waiting for free memory or disk space'
                break
            j=jobs[key]
            with safe(l/(key+'.log')).open('xb') as fp:
                proc=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(HERE/'job.py'),str(n),j['stage'],str(j['seed'])],
                      cwd=ROOT,stdout=fp,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
            active[key]=proc
            j.update(status='running',pid=proc.pid,started=now())
            log('Started',key,proc.pid)
        publish()
        if not active and not any(x['status']=='waiting' for x in jobs.values()):break
        time.sleep(2)
    if len(scores)!=len(jobs) or len(q['cases'])!=len(comparisons):
        q.update(status='review',ended=now());publish()
        raise RuntimeError('Technical failure. Retain all outputs and inspect logs.')
    environment()
    assert len({j['initial'] for j in jobs.values()})==len({j['seed'] for j in jobs.values()})
    q.update(actual_steps=sum(j['total'] for j in jobs.values()),ended=now(),status='done')
    q['summary']={k:sum(x['passed'] for x in q['cases'].values() if x['track']==k) for k in NAMES}
    q['selection']=select(q) if n==24 else ch
    publish()
    save(d/'results.json',q)
    with (d/'Review.md').open('x',encoding='utf8') as f:f.write(report(n,q))
    log('Completed',n,q['summary'],q['selection'])
    return q
if __name__=='__main__':
    if sys.argv[1:]==['--check']:check()
    else:
        assert not sys.argv[1:]
        environment()
        assert sha(HERE/'manifest.json')==read(paths(24)[1]/'approved.json')['manifest']
        first=stage(24)
        stage(25,first['selection'])
        log('Finished requested phases. No further jobs.')
