"""One training-only queue. No evaluation or workflow handoff."""
import os, sys, json, time, hashlib, subprocess
from pathlib import Path
from datetime import datetime, timezone
import psutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN='p6speed'
OUT=ROOT/'results'/RUN
LOG=ROOT/'logs'/RUN
sys.path.insert(0,str(HERE))
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
CONTROLS=read(HERE/'controls.json')
SEEDS={'Flight':830002,'Rapid':710002,'Toe':840001}
BUDGETS=dict.fromkeys(SEEDS,10000000)
def verify_manifest():
    if not __debug__ or HERE!=ROOT/'training'/RUN:raise RuntimeError('Unexpected runtime')
    for name,digest in read(HERE/'manifest.json').items():
        assert Path(name).name==name and sha(HERE/name)==digest,name
    assert sha(ROOT/'requirements-lock.txt')=='aebcef0ffd6b4f13b8290ac6483762e1bc6ab574c4bae8f006bf035e583894b2'
    return sha(HERE/'manifest.json')
def check():
    verify_manifest()
    assert set(CONTROLS)==set(SEEDS)
    for src in (OUT,LOG,ROOT/'checkpoints'/RUN):
        assert not any(f.is_junction() or f.is_symlink() for f in (src,*src.parents))
    assert not any(OUT.iterdir()) and not any((ROOT/'checkpoints'/RUN).iterdir())
    for track,key in [('Rapid','R3'),('Toe','T1'),('Flight','F1')]:
        a=CONTROLS[track]
        assert a['seed']==SEEDS[track] and a['total']==BUDGETS[track]
        assert a['edit']=={'speed_weight':1.,'motion_weight':0.}
        base=ROOT/'results'/a['previous_run']/a['key']
        orig=read(HERE/'origins.json')[key]
        cfg=read(base/'config.json')
        assert cfg['source']['model']==orig['model'] and cfg['source']['norm']==orig['norm']
        assert cfg['seed']==a['seed'] and cfg['edit']==a['edit'] and cfg['steps']==a['total']
        assert all(sha((ROOT/orig['path']).with_suffix(ext))==orig[col] for ext,col in [('.zip','model'),('.pkl','norm')])
        assert read(base/'checkpoints.json')[0]['weights']==a['initial']
    assert psutil.virtual_memory().available>7*2**30 and psutil.disk_usage(str(ROOT)).free>2*2**30

def smoke():
    from vec import _make_env
    from velocity import settings
    from sample import TASK
    import numpy as np
    for track in SEEDS:
        cut=settings(track,True)['activate_after_steps']
        with _make_env(TASK,(track,1.,0.,True),cut-128,128) as env:
            obs,_=env.reset(seed=SEEDS[track])
            for i in range(2):
                obs,r,term,trunc,info=env.step(np.zeros(6))
                assert ('speed_penalty' in info)==(i==1)
                assert np.isfinite(r) and obs.shape==(18,) and not term
            assert env.get_wrapper_attr('collected')==cut+128
        print(track,'source, control and cost boundary OK')
def publish(data):
    tmp=OUT/'queue.tmp'
    tmp.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    for n in range(30):
        try:tmp.replace(OUT/'queue.json');return
        except PermissionError:
            if n==29:raise
            time.sleep(.05)
def main():
    check()
    if sys.argv[1:]==['--check']:return smoke()
    assert sys.argv[1:]==['--train']
    with (OUT/'started.json').open('x') as f:json.dump({'pid':os.getpid(),'manifest':verify_manifest()},f)
    jobs={t:dict(seed=s,track=t,total=BUDGETS[t],status='waiting') for t,s in SEEDS.items()}
    q=dict(status='running',pid=os.getpid(),start=now(),jobs=jobs,parallelism=3,phase=6,training_only=True)
    publish(q)
    active={}
    for key,r in jobs.items():
        try:
            with (LOG/(key+'.log')).open('xb') as stream:
                proc=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(HERE/'job.py'),key],
                    cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT)
            r.update(pid=proc.pid,status='starting',started=now())
            active[key]=proc
        except Exception as exc:r.update(status='failed',error=str(exc))
        publish(q)
    while active:
        for key,proc in list(active.items()):
            r=jobs[key]
            code=proc.poll()
            path=OUT/key/'state.json'
            state=read(path) if path.is_file() else {}
            r.update({k:state[k] for k in ('steps','matched_start','matched_through','extra_cost_steps','penalty_hits','error') if k in state})
            if code is None:
                if state.get('status')=='running':r.update(status='running')
                continue
            passed=(code==0 and state.get('status')=='done' and state.get('checkpoint_verified') and state['steps']==r['total'])
            r.update(status='done' if passed else 'failed',returncode=code,ended=now())
            del active[key]
        q['updated']=now()
        publish(q)
        if active:time.sleep(2)
    q.update(status='done' if all(r['status']=='done' for r in jobs.values()) else 'failed',ended=now())
    publish(q)
    with (OUT/'results.json').open('x') as f:json.dump(q,f,indent=2)
    print(q['status'],q['ended'])
if __name__=='__main__':main()
