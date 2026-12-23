"""Fixed-budget paired fine-tuning and blinded endpoint starts for phase 4."""
from pathlib import Path
import os,sys,subprocess,time,traceback,json
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import acquire as ac,detector,protocol as pr,psutil,numpy as np
from sample import publish
root=base.parents[1];run=base.name
safe,sha,now=ac.safe,ac.sha,ac.now
out=safe(root/'results'/run);logs=safe(root/'logs'/run)
read=lambda f:json.loads(safe(f).read_bytes())
spec=read(base/'study.json')
origin=safe(root/'results'/spec['source'])
source=safe(root/'checkpoints'/spec['source']/'step-8000000')
stage,case,seed=entry=pr.plan[0]
arms=['U','H'];levels=spec['levels']
keys=[pr.jobkey(case+str(i),seed) for i in range(2)]
q=dict(history=[],completed=0,maximum=len(levels),index=1,keys=keys,skipped={},cases={case:dict(seed=seed,phase='preparing',reused=False)})
lock={f.name:sha(f) for f in base.iterdir() if f.suffix in ('.py','.json')}
jobs={};history={};errors={};held={};touched=set();starts={}
def test():
    pr.selftest();detector.selftest();ac.sensors.selftest()
    assert spec['seed']==seed and spec['steps']==pr.budget(stage)
    assert read(origin.parent/'queue.json')['status']=='done'
    assert sha(origin/'config.json')==spec['config_sha'] and sha(base/'reference.py')==spec['reward_sha']
    for ext,key in [('.zip','model'),('.pkl','norm')]:assert sha(safe(source.with_suffix(ext)))==spec['checkpoint'][key]
    orig=read(origin/'config.json')
    assert orig['seed']==seed and orig['lock']==sha(safe(root/'requirements-lock.txt'))
    for k in ['sensors.py','bilateral.py','vec.py','detector.py','measures.py','stride.py','rules.json']:
        assert orig['files'][k]==lock[k],k
    assert read(root/'results/p4e09/queue.json')['status']=='done'
    for i,k in enumerate(keys):
        g=case+str(i)
        r=spec['resume'][g]
        assert r['source']=='p4e09/'+k
        prev=root/'results'/r['source']
        assert sha(safe(prev/'config.json'))==r['config_sha']
        cfg=read(prev/'config.json')
        assert cfg['seed']==seed and cfg['reward_arm']==g and cfg['lr']==spec['lr']
        assert cfg['checkpoint']==spec['checkpoint'] and cfg['source']==spec['source']
        assert r['checkpoint']==read(prev/'checkpoints.json')[-1] and r['checkpoint']['steps']==2000000
        for f,h in lock.items():
            if f not in ('train.py','batch.py','protocol.py','study.json'):
                assert cfg['files'][f]==h,f
        for ext,key in [('.zip','model'),('.pkl','norm')]:
            assert sha(safe(root/'checkpoints'/r['source']/('step-2000000'+ext)))==r['checkpoint'][key]
def note(msg):
    print(now(),msg,flush=True)
    q['history'].append(msg)
def save(state='training',phase=None):
    if phase:q['cases'][case]['phase']=phase
    h=[history[n] for n in sorted(history)]
    latest=[next((r['R'+str(i)] for r in reversed(h) if r['R'+str(i)]),None) for i in [0,1]]
    q.update(status=state,time=now(),completed=sum(bool(r['steps'] in levels and r['R0'] and r['R1']) for r in h))
    results=[dict(case=case,seed=seed,stage=stage,steps=h[-1]['steps'],R0=latest[0],R1=latest[1])] if h else []
    outcome='Paired checkpoints evaluated: '+str(q['completed'])+'/4'
    if len(held)==5:outcome+=' | Held-out evaluation complete. Single training seed.'
    if errors:q.update(error=str(errors)[-520:])
    publish(out/'results.json',dict(results=results,history=h,verdict={case:outcome},heldout=held,time=q['time']))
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
def evaluate(i,n,hold=False):
    g=case+str(i);k=keys[i]
    who=arms[i] if n else 'Source'
    msg=('Held-out' if hold else 'Development')+f' {who} +{n:,}'
    save(phase=msg)
    if n:
        cfg=read(out/k/'config.json')
        ref=read(origin/'config.json')
        for f in ['seed','workers','envs','batch_size','epochs','rollout','policy','feature_stats','mlp','gamma','gae_lambda','versions','lock','device','target_kl']:
            assert ref[f]==cfg[f],f
        assert cfg['files']==lock and cfg['steps']==spec['steps'] and cfg['reward_arm']==g and cfg['lr']==spec['lr']
        assert cfg['source']==spec['resume'][g]['source'] and cfg['checkpoint']==spec['resume'][g]['checkpoint']
    ids=range(510000,510020) if hold else pr.starts(*entry)
    rec=ac.capture(seed,g,n,ids,hold)
    file=safe(ac.out/(rec['label']+'.npz'))
    rows=detector.score(rec,file)
    with np.load(file,allow_pickle=False) as z:
        for r in rows:
            a=str(r['start'])
            pr.inspect_walk(r,z['p'+a],z['f'+a],case)
    fingerprints=[x['initial_hash'] for x in rows]
    assert len(set(fingerprints))==20 and starts.setdefault(hold,fingerprints)==fingerprints
    publish(file.with_suffix('.scores.json'),dict(label=rec['label'],episodes=rows))
    s=pr.label(rows,n)
    if hold:held['source' if not n else ('resume' if n==2000000 else 'R')+str(i)]=s
    elif not n:history[0]=dict(steps=0,R0=s,R1=s)
    else:history.setdefault(n,dict(steps=n,R0=None,R1=None))['R'+str(i)]=s
    note(msg+f" | walks {s['walking']}/20 | toe {s['symptom_n']} | rapid {s['fast_n']} among walks")
    save(phase='training' if jobs else 'evaluating')
    return s
def error(key):
    errors[key]=traceback.format_exc()[-1000:]
    print(errors[key],flush=True);note(key+' failed, see queue log')
def main():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==root/'.venv' and run=='p4e10'
    assert not (out/'queue.json').exists()
    (out/'started.txt').open('x').write(now())
    publish(out/'locked.json',dict(time=now(),files=lock,plan=pr.plan))
    ac.out.mkdir();save('testing')
    test()
    screen=evaluate(0,0)
    assert screen['eligible_baseline'],'Source did not meet the walking and toe-support screen'
    for i in [0,1]:
        try:launch(i)
        except Exception:error(arms[i])
    while jobs:
        for i,proc in list(jobs.items()):
            k=keys[i];rc=proc.poll()
            idx=out/k/'checkpoints.json'
            if idx.exists():
                points={e['steps'] for e in read(idx)}
                for n in [2000000,*levels]:
                    if n in points and (i,n) not in touched:
                        touched.add((i,n))
                        try:evaluate(i,n)
                        except Exception:error(arms[i]+' '+str(n))
            if rc is not None:
                del jobs[i]
                try:
                    if rc:raise RuntimeError(f'{k} exit status {rc}')
                    s=read(out/k/'summary.json')
                    assert s['steps']==10000000 and s['adam_steps']==390650 and s['reloaded']
                    note(arms[i]+' completed +10M')
                except Exception:error(arms[i])
            save(phase='training' if jobs else 'finalizing')
        if jobs:time.sleep(2)
    if len(touched)!=10:errors['incomplete']='Missing checkpoints'
    if errors:save('failed','failed');return
    assert q['completed']==4 and len({read(out/k/'summary.json')['initial'] for k in keys})==2
    for i,k in enumerate(keys):
        zero=read(out/k/'checkpoints.json')[0]
        assert zero==spec['resume'][case+str(i)]['checkpoint']
    evaluate(0,0,True)
    for n in [2000000,levels[-1]]:
        for i in [0,1]:evaluate(i,n,True)
    note('All four milestones and held-out starts evaluated. Phase 4 only.')
    save('done','complete')
if __name__=='__main__':
    try:main()
    except Exception:
        error('batch');save('failed','failed');raise
