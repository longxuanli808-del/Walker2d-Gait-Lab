"""CPU queue for matched Flight arms and separate single-factor diagnostics."""
from pathlib import Path
from datetime import datetime, timezone
import json, sys, os, subprocess, time, traceback, hashlib
import psutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'results/p6next'
LOG=ROOT/'logs/p6next'
sys.path.insert(0,str(HERE))
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(path):return json.loads(path.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
PLAN=read(HERE/'plan.json')
def check(smoke):
    from job import verify_manifest
    verify_manifest()
    assert set(PLAN['order'])==set(PLAN['jobs']) and len(PLAN['jobs'])==7
    assert not any(OUT.iterdir()) and not any((ROOT/'checkpoints/p6next').iterdir())
    assert psutil.virtual_memory().available>7*2**30 and psutil.disk_usage(str(ROOT)).free>3*2**30
    for x in (OUT,LOG,ROOT/'checkpoints/p6next'):
        assert not any(q.is_junction() or q.is_symlink() for q in (x,*x.parents))
    previous=set()
    for prefix in ('p5*','p67*','p6check','p6review'):
        for folder in (ROOT/'results').glob(prefix):
            for f in folder.rglob('score.json'):
                a=read(f)
                if isinstance(a,dict):previous.update(r['start'] for r in a.get('rows',[]) if 'start' in r)
    for k,j in PLAN['jobs'].items():
        t=j['track']
        ref=read(HERE/'origins.json')[{'Flight':'F1','Rapid':'R3','Toe':'T1'}[t]]
        assert all(sha((ROOT/ref['path']).with_suffix(s))==ref[f] for s,f in [('.zip','model'),('.pkl','norm')])
        if t=='Flight':
            assert not previous.intersection(j['starts'])
            pilot=read(ROOT/'results/p6check/Flight/New-100/score.json')
            assert pilot['joint']>=16 and pilot['unscored']==0 and 10*pilot['symptom_n']<=pilot['walking']
        else:
            assert read(ROOT/'results/p6review'/t/'progress.json')['status']=='done'
            assert read(ROOT/'results/p6check'/t/('New-'+str(int(j['gain']*100)))/'score.json')['starts']==j['starts']
        if smoke:
            import numpy as np
            from vec import _make_env
            from sample import TASK
            from velocity import settings
            edit=j['edit']
            cfg=settings(t,j['variant'],edit)
            with _make_env(TASK,(t,edit['speed_weight'],edit['motion_weight'],j['variant']),cfg['activate_after_steps'] or 0,128) as e:
                obs,_=e.reset(seed=j['seed'])
                for z in range(2):
                    obs,r,_,_,info=e.step(np.zeros(6))
                    assert np.isfinite(r) and obs.shape==(18,)
                    assert ('speed_penalty' in info)==(cfg['enabled'] and t!='Toe')
            print(j['label'],'verified')
def save(q):
    q['updated']=now()
    tmp=OUT/'queue.tmp'
    tmp.write_text(json.dumps(q,indent=2,allow_nan=False))
    for i in range(40):
        try:tmp.replace(OUT/'queue.json');return
        except PermissionError:
            if i==39:raise
            time.sleep(.04)
def spawn(k,r,phase):
    args={'train':['job.py',k],'score':['assess.py',k],'verify':['assess.py','--rescore',k,r['track']]}[phase]
    with (LOG/(k+'-'+phase+'.log')).open('xb') as fp:
        proc=subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(HERE/args[0]),*args[1:]],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=fp,stderr=subprocess.STDOUT)
    r.update(pid=proc.pid,status='starting' if phase=='train' else 'scoring')
    if phase=='train':r['started']=now()
    print(now(),k,phase,proc.pid,flush=True)
    return phase,proc
def finish(k,r):
    result=read(OUT/'blind'/k/'verified.json')
    all_starts=PLAN['jobs'][k]['starts']
    expected=read(OUT/'blind'/k/'score.json')
    assert len(set(result['initial_hashes']))==20 and expected['starts']==all_starts
    if r['track']!='Flight':
        old=read(ROOT/'results/p6check'/r['track']/('New-'+str(int(100*PLAN['jobs'][k]['gain'])))/'score.json')
        assert [x['initial_hash'] for x in old['rows']]==result['initial_hashes']
    for f in ['joint','walking','tracking','symptom_n','unscored','decision','passed','mae_m_s','response_m_s','trace_sha256']:
        r[f]=result[f]
    r.update(status='done',ended=now())
def main():
    check(sys.argv[1:]==['--check'])
    if sys.argv[1:]==['--check']:return
    assert sys.argv[1:]==['--run']
    jobs={k:dict(status='waiting',steps=0,**{f:PLAN['jobs'][k][f] for f in ('track','seed','label','total')}) for k in PLAN['order']}
    q=dict(start=now(),status='running',parallelism=PLAN['parallelism'],jobs=jobs,pid=os.getpid(),manifest=sha(HERE/'manifest.json'))
    with (OUT/'started.json').open('x') as fp:json.dump(q,fp)
    save(q)
    active={}
    while True:
        for k,(phase,proc) in list(active.items()):
            r=jobs[k]
            code=proc.poll()
            if phase=='train' and (OUT/k/'state.json').is_file():
                s=read(OUT/k/'state.json')
                r.update({f:s[f] for f in ('steps','matched_start','matched_through','error') if f in s})
                if s['status']=='running':r['status']='running'
            if code is None:continue
            del active[k]
            try:
                if code!=0:raise RuntimeError(f'{phase} exited {code}, see {k}-{phase}.log')
                if phase=='train':
                    s=read(OUT/k/'state.json')
                    assert s['checkpoint_verified'] and s['matched_start'] and s['steps']==r['total']
                    r['trained']=now()
                    active[k]=spawn(k,r,'score')
                elif phase=='score':active[k]=spawn(k,r,'verify')
                else:finish(k,r)
            except Exception as err:
                traceback.print_exc()
                r.update(status='failed',ended=now(),error=r.get('error',repr(err)))
        for k,r in jobs.items():
            if len(active)>=q['parallelism']:break
            if r['status']=='waiting':
                try:active[k]=spawn(k,r,'train')
                except Exception as err:r.update(status='failed',ended=now(),error=repr(err))
        save(q)
        if not active:break
        time.sleep(2)
    q.update(ended=now(),status='done' if all(x['status']=='done' for x in jobs.values()) else 'failed')
    try:
        group=[k for k in jobs if jobs[k]['track']=='Flight']
        if all(jobs[k]['status']=='done' for k in group):
            for field in ['initial','common_rollout']:
                assert len({read(OUT/k/'state.json')[field] for k in group})==1
            assert len({tuple(read(OUT/'blind'/k/'verified.json')['initial_hashes']) for k in group})==1
            q['flight_pairing_verified']=True
    except Exception:
        traceback.print_exc()
        q.update(status='failed',flight_pairing_verified=False)
    save(q)
    with (OUT/'results.json').open('x') as fp:json.dump(q,fp,indent=2)
if __name__=='__main__':main()
