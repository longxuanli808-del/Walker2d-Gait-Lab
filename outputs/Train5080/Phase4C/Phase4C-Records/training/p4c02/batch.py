"""Bounded detached Windows job. Train each pair from scratch and score the fixed endpoints."""
import sys,os,json,subprocess,hashlib,traceback,time,csv,io
from pathlib import Path
from datetime import datetime,timezone
base=Path(__file__).resolve().parent
root=base.parents[1]; run=base.name
sys.path.insert(0,str(base))
from protocol import cases,plan,jobkey,starts,symptom,assess,verdict,peak20
out=root/'results'/run
logs=root/'logs'/run
queue=dict(history=[],completed=0,maximum=len(plan),index=0,keys=[])
results=[]
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def save(status,**kwargs):
    queue.update(status=status,time=now(),**kwargs)
    tmp=out/'queue.tmp'
    tmp.write_text(json.dumps(queue),encoding='utf8')
    for retry in range(20):
        try:tmp.replace(out/'queue.json');break
        except PermissionError:time.sleep(.1)
    else:raise OSError('Cannot publish queue status')
    print(now(),status,queue.get('case'),queue.get('seed'),flush=True)
def main():
    assert root==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
    assert Path(sys.prefix).resolve()==root/'.venv'
    assert not (out/'queue.json').exists()
    (out/'started.txt').open('x').write(now())
    save('testing')
    import acquire as ac,detector as det,psutil,numpy as np
    from sample import publish
    from gait_reward import Walk
    lock={f.name:ac.sha(f) for f in base.iterdir() if f.suffix in ('.py','.json')}
    publish(out/'locked.json',dict(time=now(),files=lock,plan=plan))
    ac.safe(ac.out).mkdir()
    from protocol import inspect_walk
    import stride
    ac.sensors.selftest();det.selftest();stride.selftest()
    fixture=np.zeros((3500,5));fixture[90:100,0:2]=2.
    assert peak20(fixture)==4.
    assert not symptom('impact',dict(eligible=True,pace=True,peak20_bw=4))
    assert not symptom('cadence',dict(eligible=True,pace=True,switch_hz=5))
    assert symptom('cadence',dict(eligible=True,pace=True,switch_hz=5.01))
    with ac.gym.make(ac.TASK) as ref:
        for c in cases:
            for version in '01':
                with Walk(ac.gym.make(ac.TASK),c+version) as e:
                    o,_=e.reset(seed=3917);r,_=ref.reset(seed=3917)
                    assert np.array_equal(o,r)
                    for _ in range(24):
                        a=np.zeros(6,dtype='f')
                        o,rw,t,u,_=e.step(a);r,_,rt,ru,_=ref.step(a)
                        assert np.isfinite(rw) and (t,u)==(rt,ru) and np.array_equal(o,r)
                        if t or u:break
    queue['history'].append('Verified wrapper parity, sensors and stride fixtures.')
    for index,(stage,c,seed) in enumerate(plan,1):
        assert all(ac.sha(base/k)==v for k,v in lock.items())
        groups=[c+'0',c+'1'];keys=[jobkey(g,seed) for g in groups]
        steps=2000000 if stage=='pilot' else 10000000
        assert psutil.virtual_memory().available>5*2**30,'Insufficient free RAM'
        save('training',stage=stage,index=index,case=c,seed=seed,keys=keys)
        procs=[]
        for g,key in zip(groups,keys):
            with (logs/(key+'.log')).open('xb') as log:
                cmd=[sys.executable,'-I','-B','-X','utf8','-u',str(base/'train.py'),stage,g,str(seed)]
                proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True)
                procs.append((key,proc))
        statuses={k:p.wait() for k,p in procs}
        if any(statuses.values()):raise RuntimeError(str(statuses))
        pair=[json.loads((out/k/'summary.json').read_bytes()) for k in keys]
        assert all(s['steps']==steps and s['reloaded'] for s in pair)
        assert pair[0]['initial']==pair[1]['initial']
        save('evaluating')
        arms=[]
        for g in groups:
            rec=ac.capture(seed,g,steps,starts(stage,c))
            lab=rec['label'];file=ac.out/(lab+'.npz')
            rows=det.score(rec,file)
            with np.load(file,allow_pickle=False) as arrays:
                for x in rows:
                    x['signed_mean_deg']=float(np.rad2deg(arrays['p'+str(x['start'])][126:,2].astype('f8')).mean()) if x['full'] else None
                    inspect_walk(x,arrays['p'+str(x['start'])],arrays['f'+str(x['start'])])
                    x['symptom']=symptom(c,x)
            publish(ac.out/(lab+'.scores.json'),dict(label=lab,episodes=rows))
            arms.append(rows)
        score=assess(stage,c,seed,*arms)
        score.update(steps=steps,time=now())
        results.append(score)
        publish(out/'results.json',dict(results=results,verdict=verdict(results),time=now()))
        msg=f"{stage} {c} {seed} | matched {score['matched']}/20 | R0 {score['R0_hits']} -> R1 {score['R1_hits']} | R1 walk {score['R1']['walking']}/20 | "
        msg+=('pass' if score['passed'] else 'miss: '+','.join(k for k,v in score['gates'].items() if not v))
        print(msg,flush=True);queue['history'].append(msg)
        queue['completed']=index
    queue['history']+=[k+' '+v for k,v in verdict(results).items()]
    save('done')
if __name__=='__main__':
    try:main()
    except BaseException as e:
        traceback.print_exc()
        if queue.get('status'):save('failed',error=repr(e)[:240])
        sys.exit(1)
