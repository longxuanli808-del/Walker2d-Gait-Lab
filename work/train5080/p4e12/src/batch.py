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
source=safe(root/'checkpoints'/spec['source']/'step-18000000')
stage,case,seed=entry=pr.plan[0]
arms=['H','V4'];levels=spec['levels']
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
    assert orig['reward_arm']=='heel1' and orig['lr']==spec['lr']
    assert orig['files']['gait_reward.py']==spec['prev_heel_sha'] and lock['gait_reward.py']==spec['v4_sha']
    assert spec['checkpoint']==read(origin/'checkpoints.json')[-1] and spec['checkpoint']['steps']==18000000
    assert spec['levels']==[20000000,22000000,24000000,26000000]
    for f in ['reference.py','sample.py','heel.py']:
        assert orig['files'][f]==lock[f],f
    import gait_reward
    gait_reward.selftest()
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
    if len(held)==3:outcome+=' | Held-out evaluation complete. Single training seed.'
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
    initial=n==18000000
    who='Source' if initial else arms[i]
    msg=('Held-out' if hold else 'Development')+f' {who} +{n:,}'
    save(phase=msg)
    if not initial:
        cfg=read(out/k/'config.json')
        ref=read(origin/'config.json')
        for f in ['seed','workers','envs','batch_size','epochs','rollout','policy','feature_stats','mlp','gamma','gae_lambda','versions','lock','device','target_kl']:
            assert ref[f]==cfg[f],f
        assert cfg['files']==lock and cfg['steps']==spec['steps'] and cfg['reward_arm']==g and cfg['lr']==spec['lr']
        assert cfg['source']==spec['source'] and cfg['checkpoint']==spec['checkpoint']
    ids=range(540000,540020) if hold else pr.starts(*entry)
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
    if hold:held['source' if initial else 'R'+str(i)]=s
    elif initial:history[n]=dict(steps=n,R0=s,R1=s)
    else:history.setdefault(n,dict(steps=n,R0=None,R1=None))['R'+str(i)]=s
    note(msg+f" | walks {s['walking']}/20 | toe {s['symptom_n']} | rapid {s['fast_n']} among walks")
    save(phase='training' if jobs else 'evaluating')
    return s
def error(key):
    errors[key]=traceback.format_exc()[-1000:]
    print(errors[key],flush=True);note(key+' failed, see queue log')
def main():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==root/'.venv' and run=='p4e12'
    assert not (out/'queue.json').exists()
    (out/'started.txt').open('x').write(now())
    publish(out/'locked.json',dict(time=now(),files=lock,plan=pr.plan))
    ac.out.mkdir();save('testing')
    test()
    screen=evaluate(0,18000000)
    assert screen['walking']==13 and screen['symptom_n']==13, 'Source re-evaluation failed'
    note('Exploratory continuation. Prior V3 source below 16 walks. No qualification claimed.')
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
                    assert s['steps']==26000000 and s['adam_steps']==1015690 and s['reloaded']
                    note(arms[i]+' completed +26M')
                except Exception:error(arms[i])
            save(phase='training' if jobs else 'finalizing')
        if jobs:time.sleep(2)
    if len(touched)!=8:errors['incomplete']='Missing checkpoints'
    if errors:save('failed','failed');return
    assert q['completed']==4 and len({read(out/k/'summary.json')['initial'] for k in keys})==1
    assert len({read(out/k/'state.json')['common_rollout'] for k in keys})==1
    for i,k in enumerate(keys):
        zero=read(out/k/'checkpoints.json')[0]
        assert zero==spec['checkpoint']
    evaluate(0,18000000,True)
    for i in [0,1]:evaluate(i,levels[-1],True)
    note('All four milestones and held-out starts evaluated. Phase 4 only.')
    save('done','complete')
if __name__=='__main__':
    try:main()
    except Exception:
        error('batch');save('failed','failed');raise
