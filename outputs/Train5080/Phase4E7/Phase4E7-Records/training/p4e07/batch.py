"""Two independent PPO fits. Evaluate immutable milestones without blocking training."""
from pathlib import Path
import os,sys,subprocess,time,traceback,json,hashlib
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import acquire as ac,detector,protocol as pr,psutil,numpy as np
from sample import publish
from reproduction import compare
root=base.parents[1];run=base.name
safe,sha,now=ac.safe,ac.sha,ac.now
out=safe(root/'results'/run);logs=safe(root/'logs'/run);ck=safe(root/'checkpoints'/run)
read=lambda f:json.loads(safe(f).read_bytes())
spec=read(base/'study.json')
origin=safe(root/'results/p4e06')
frozen=origin/'diagnostics'
Akey='cadence1-47401'
Afile='s47401-cadence1-2M.npz'
Apath=safe(root/'checkpoints/p4e06'/Akey/'step-2000000')
stage,case,seed=entry=pr.plan[0]
arms=['B','C'];levels=range(2000000,10000001,2000000)
keys=[pr.jobkey(case+str(i),seed) for i in range(2)]
q=dict(history=[],completed=0,maximum=5,index=1,keys=keys,skipped={},cases={case:dict(seed=seed,phase='preparing',reused=False)})
lock={f.name:sha(f) for f in base.iterdir() if f.suffix in ('.py','.json')}
jobs={};history={};errors={};touched=set()
def baseline():
    return read(frozen/'s47401-cadence0-2M.scores.json')['episodes']
def test():
    pr.selftest();detector.selftest();ac.sensors.selftest()
    assert spec['seed']==seed and spec['steps']==pr.budget(stage)
    assert read(origin/'queue.json')['status']=='done'
    for f,h in spec['source_hashes'].items():assert sha(safe(origin/f))==h
    for ext,key in [('.zip','model'),('.pkl','norm')]:assert sha(safe(Apath.with_suffix(ext)))==spec['A'][key]
    assert pr.label(baseline())['eligible_baseline']
    orig=read(origin/Akey/'config.json')
    assert orig['seed']==seed and orig['lock']==sha(safe(root/'requirements-lock.txt'))
    for k in ['train.py','acquire.py','sensors.py','bilateral.py','vec.py','detector.py','measures.py','sample.py','stride.py','rules.json']:
        assert orig['files'][k]==lock[k],k
    if run!='p4e07':assert compare([Apath,Apath],[frozen/Afile,frozen/Afile])['matched']
def note(msg):
    print(now(),msg,flush=True)
    q['history'].append(msg)
def save(state='training',phase=None):
    if phase:q['cases'][case]['phase']=phase
    h=[history[n] for n in sorted(history)]
    latest=[next((r['R'+str(i)] for r in reversed(h) if r['R'+str(i)]),None) for i in [0,1]]
    q.update(status=state,time=now(),completed=sum(bool(r['R0'] and r['R1']) for r in h))
    results=[dict(case=case,seed=seed,stage=stage,steps=h[-1]['steps'],R0=latest[0],R1=latest[1])] if h else []
    outcome='Checkpoints evaluated: '+str(q['completed'])+'/5'
    if q['completed']==5:
        outcome='10M vs frozen reference | '+' | '.join(a+(' passed screen' if h[-1]['vs_baseline'][a]['passed'] else ' missed screen') for a in arms)
    if errors:q.update(error=str(errors)[-520:])
    publish(out/'results.json',dict(results=results,history=h,verdict={case:outcome},time=q['time']))
    publish(out/'queue.json',q)
def launch(i):
    k=keys[i]
    assert all(sha(base/f)==h for f,h in lock.items())
    if psutil.virtual_memory().available<5*2**30:raise MemoryError('Less than 5 GiB available at launch')
    with (logs/(k+'.log')).open('xb') as f:
        proc=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(base/'train.py'),stage,case+str(i),str(seed)],cwd=root,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
    jobs[i]=proc
    note(f'Started {arms[i]} pid {proc.pid}')
    save(phase='training')
def evaluate(i,n):
    g=case+str(i);k=keys[i]
    save(phase=f'Evaluating {arms[i]} at {n//1000000}M')
    cfg=read(out/k/'config.json')
    ref=read(origin/Akey/'config.json')
    for f in ['seed','workers','envs','batch_size','epochs','lr','rollout','policy','feature_stats','mlp','gamma','gae_lambda','versions','lock','device','target_kl']:
        assert ref[f]==cfg[f],f
    assert cfg['files']==lock and cfg['steps']==10000000 and cfg['reward_arm']==g
    assert read(out/k/'state.json')['initial']==spec['initial']
    rec=ac.capture(seed,g,n,pr.starts(*entry))
    file=safe(ac.out/(rec['label']+'.npz'))
    rows=detector.score(rec,file)
    with np.load(file,allow_pickle=False) as z:
        for r in rows:
            a=str(r['start'])
            pr.inspect_walk(r,z['p'+a],z['f'+a],case)
    publish(file.with_suffix('.scores.json'),dict(label=rec['label'],episodes=rows))
    if i==0 and n==2000000:
        match=compare([Apath,ck/k/'step-2000000'],[frozen/Afile,file])
        publish(out/'reproduction.json',match)
        note('A vs B at 2M | '+str(match))
    score=pr.assess(*entry,baseline(),rows)
    score.update(steps=n,reference_steps=2000000)
    s=dict(score['R1'],steps=n)
    row=history.setdefault(n,dict(steps=n,R0=None,R1=None,vs_baseline={}))
    row['R'+str(i)]=s
    row['vs_baseline'][arms[i]]=score
    note(f"{arms[i]} {n//1000000}M | walks {s['walking']}/20 | "+(f"rapid short steps {s['symptom_n']}/{s['walking']}" if s['walking'] else 'target unassessable'))
    save(phase='training' if jobs else 'evaluating')
def error(key):
    errors[key]=traceback.format_exc()[-1000:]
    print(errors[key],flush=True);note(key+' failed, see queue log')
def main():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==root/'.venv' and run=='p4e07'
    assert not (out/'queue.json').exists()
    (out/'started.txt').open('x').write(now())
    publish(out/'locked.json',dict(time=now(),files=lock,plan=pr.plan))
    ac.out.mkdir();save('testing')
    test()
    for i in [0,1]:
        try:launch(i)
        except Exception:error(arms[i])
    while jobs:
        for i,proc in list(jobs.items()):
            k=keys[i];rc=proc.poll()
            idx=out/k/'checkpoints.json'
            if idx.exists():
                points={e['steps'] for e in read(idx)}
                for n in levels:
                    if n in points and (i,n) not in touched:
                        touched.add((i,n))
                        try:evaluate(i,n)
                        except Exception:error(arms[i]+' '+str(n))
            if rc is not None:
                del jobs[i]
                try:
                    if rc:raise RuntimeError(f'{k} exit status {rc}')
                    s=read(out/k/'summary.json')
                    assert s['steps']==10000000 and s['adam_steps']==390650 and s['reloaded'] and s['initial']==spec['initial']
                    note(arms[i]+' completed 10M')
                except Exception:error(arms[i])
            save(phase='training' if jobs else 'finalizing')
        if jobs:time.sleep(2)
    if len(touched)!=10:errors['incomplete']='Missing checkpoints'
    if errors:save('failed','failed')
    else:
        assert q['completed']==5
        note('All five milestones evaluated. Phase 4 only.')
        save('done','complete')
if __name__=='__main__':
    try:main()
    except Exception:
        error('batch');save('failed','failed');raise

