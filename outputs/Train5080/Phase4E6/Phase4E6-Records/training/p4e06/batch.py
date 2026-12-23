"""Three guarded pilot jobs with a separate R0 screen and R1 trigger per case."""
import sys,os,time,subprocess,json,traceback,shutil,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from protocol import plan,jobkey,starts,assess,verdict,selftest,inspect_walk
import acquire as ac, detector, psutil, numpy as np
from sample import publish
root=base.parents[1];run=base.name
safe,sha,now=ac.safe,ac.sha,ac.now
out=safe(root/'results'/run);logs=safe(root/'logs'/run);ck=safe(root/'checkpoints'/run)
read=lambda f:json.loads(safe(f).read_bytes())
spec=read(base/'study.json')
origins=spec['origins']
queue=dict(history=[],completed=0,maximum=len(plan),index=1,keys=[],skipped={},cases={
    c:dict(seed=s,phase='queued',reused=c in origins) for _,c,s in plan})
scores={};jobs={};ready={};r0={};finished=set();errors={}
lock={f.name:sha(f) for f in base.iterdir() if f.suffix in ('.py','.json')}
def save(status='training'):
    current=[scores[c] for _,c,_ in plan if c in scores]
    publish(out/'results.json',dict(results=current,verdict=verdict(current),time=now()))
    queue.update(status=status,time=now(),keys=[j[0] for j in jobs.values()],completed=len(finished))
    publish(out/'queue.json',queue)
def note(c,msg):
    line=f'{c} | {msg}';print(now(),line,flush=True);queue['history'].append(line)
def key(c,i):
    return jobkey(c+str(i),queue['cases'][c]['seed'])
def reuse(c):
    origin=origins[c];src=origin['source'];k=origin['key']
    loc=safe(root/'results'/src/k)
    cfg=read(loc/'config.json')
    assert sha(loc/'config.json')==origin['config_sha']
    assert cfg['files']['gait_reward.py']==origin['reward_sha']==sha(safe(root/'training'/src/'gait_reward.py'))
    assert cfg['seed']==queue['cases'][c]['seed'] and cfg.get('target_kl') is None
    assert read(loc/'summary.json')['initial']==origin['initial']
    assert read(loc/'state.json')['status']=='done' and read(loc/'checkpoints.json')[-1]==origin['checkpoint']
    dest=safe(out/key(c,0));dest.mkdir()
    destck=safe(ck/key(c,0));destck.mkdir()
    for f in ['checkpoints.json','config.json','metrics.jsonl','progress.log','summary.json']:
        shutil.copyfile(safe(loc/f),dest/f)
    for h in read(loc/'checkpoints.json'):
        for suffix,label in [('zip','model'),('pkl','norm')]:
            f=safe(root/'checkpoints'/src/k/f"step-{h['steps']}.{suffix}")
            assert sha(f)==h[label]
            shutil.copyfile(f,destck/f.name)
    st=read(loc/'state.json')
    previews=read(loc/'previews.json')
    for row in previews:
        f=safe(loc/f"clip-{row['steps']}.json")
        assert read(f)['seed']==(406000 if c=='flight' else 407000)
        shutil.copyfile(f,dest/f.name)
        if c=='flight':
            # The archived display originally scored cadence. Never carry its target
            # or strict label into the flight-specific panel without a fresh evaluation.
            row.update(gait=None,symptom=None)
            if row.get('preview_full'):
                row['ground']=row['unloaded']<=.20
                from protocol import CHECKS
                row['gait']=all(row[k] for k in CHECKS[:-1]) and row['speed']>=1.
                row['symptom']=row['unloaded']>.10 if row['gait'] else None
    publish(dest/'previews.json',previews)
    st.update(group=c+'0',run=run,reused=True,origin=origin)
    publish(dest/'state.json',st)
    note(c,'Frozen baseline verified from '+src+'/'+k)
def launch(c,i):
    assert c not in jobs and (i==0 or scores[c]['R0']['eligible_baseline'])
    assert all(sha(base/f)==h for f,h in lock.items())
    if psutil.virtual_memory().available<5*2**30:raise MemoryError('Less than 5 GiB available at launch')
    k=key(c,i)
    with (logs/(k+'.log')).open('xb') as f:
        proc=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(base/'train.py'),'pilot',c+str(i),
            str(queue['cases'][c]['seed'])],cwd=root,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
    jobs[c]=(k,i,proc)
    queue['cases'][c]['phase']=f'R{i} training'
    note(c,f'Started R{i} pid {proc.pid}');save()
def evaluate(c,i):
    k=key(c,i);seed=queue['cases'][c]['seed']
    queue['cases'][c]['phase']=f'R{i} evaluation';save()
    summ=read(out/k/'summary.json')
    assert summ['steps']==2000000 and summ['reloaded']
    if i:
        assert summ['initial']==read(out/key(c,0)/'summary.json')['initial']
        cfg=[read(out/key(c,j)/'config.json') for j in range(2)]
        for field in ['seed','steps','workers','envs','batch_size','epochs','lr','rollout','policy','feature_stats','mlp','gamma','gae_lambda','versions','lock','device']:
            assert cfg[0][field]==cfg[1][field],field
        assert all(z.get('target_kl') is None for z in cfg)
    rec=ac.capture(seed,c+str(i),2000000,starts('pilot',c,seed))
    name=rec['label'];file=ac.out/(name+'.npz')
    rows=detector.score(rec,file)
    with np.load(file,allow_pickle=False) as z:
        for r in rows:
            a=str(r['start'])
            inspect_walk(r,z['p'+a],z['f'+a],c)
    json.dumps(rows,allow_nan=False)
    publish(ac.out/(name+'.scores.json'),dict(label=name,episodes=rows))
    if not i:r0[c]=rows
    score=assess('pilot',c,seed,r0[c],rows if i else None)
    scores[c]=score
    s=score[f'R{i}']
    note(c,f"R{i} walks {s['walking']}/20, strict {s['strict_walks']}/20, target "+(f"{s['symptom_n']}/{s['walking']}" if s['walking'] else 'unscored'))
    if not i and s['eligible_baseline']:
        launch(c,1)
    else:
        queue['cases'][c]['phase']='complete' if i else 'screen missed'
        finished.add(c)
        if not i:note(c,'R1 skipped because the R0 screen failed')
        else:note(c,'Matched '+str(score['matched'])+' | '+verdict([score])[c])
        save()
def fail(c):
    errors[c]=traceback.format_exc()[-1600:];print(errors[c],flush=True)
    queue['cases'][c].update(phase='failed',error=errors[c][-300:])
    finished.add(c)
    note(c,'Task failed, see queue log');save()
def main():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
    assert Path(sys.prefix).resolve()==root/'.venv' and run=='p4e06'
    assert not (out/'queue.json').exists()
    (out/'started.txt').open('x').write(now())
    publish(out/'locked.json',dict(time=now(),files=lock,plan=plan))
    ac.out.mkdir();save('testing')
    selftest();detector.selftest();ac.sensors.selftest()
    launch('impact',0)
    for c in ('cadence','flight'):
        try:reuse(c);evaluate(c,0)
        except Exception:fail(c)
    while jobs:
        for c,(k,i,proc) in list(jobs.items()):
            rc=proc.poll()
            if rc is None:continue
            del jobs[c]
            try:
                if rc:raise RuntimeError(f'{k} exit status {rc}')
                evaluate(c,i)
            except Exception:fail(c)
        time.sleep(1)
    assert len(finished)==len(plan)
    save('failed' if errors else 'done')
if __name__=='__main__':
    try:main()
    except Exception:
        traceback.print_exc();queue['error']=traceback.format_exc()[-350:];save('failed');raise
