"""Phase 6 Rapid E/F continuation fits and frozen checkpoint evaluation."""
from pathlib import Path
from datetime import datetime, timezone
import json, sys, os, subprocess, time, traceback, hashlib
import psutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'results/p6rapidef'
LOG=ROOT/'logs/p6rapidef'
sys.path.insert(0,str(HERE))
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(path):return json.loads(path.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
PLAN=read(HERE/'plan.json')
def check(smoke):
    from job import verify_manifest
    verify_manifest()
    assert PLAN['order']==['Rapid-E','Rapid-F'] and set(PLAN['jobs'])==set(PLAN['order']) and PLAN['parallelism']==2
    assert not any(OUT.iterdir()) and not any((ROOT/'checkpoints/p6rapidef').iterdir())
    assert psutil.virtual_memory().available>7*2**30 and psutil.disk_usage(str(ROOT)).free>3*2**30
    for x in (OUT,LOG,ROOT/'checkpoints/p6rapidef'):
        assert not any(q.is_junction() or q.is_symlink() for q in (x,*x.parents))
    ref=PLAN['source']
    assert ref['path']=='checkpoints/p6v2/Rapid-V2/step-10000000'
    assert all(sha((ROOT/ref['path']).with_suffix(s))==ref[f] for s,f in [('.zip','model'),('.pkl','norm')])
    assert read(ROOT/'results/p6rapidab/results.json')['matched_hashes']==PLAN['start_hashes']
    prior=ROOT/'results/p6v2'
    assert read(prior/'Rapid-V2'/'state.json')['status']=='done'
    old=read(prior/'blind'/'Rapid-V2'/'score.json')
    for k,j in PLAN['jobs'].items():
        assert j['track']=='Rapid' and j['seed']==710002 and k=='Rapid-'+j['variant']
        assert j['control']=='Rapid-V2' and j['total']==2_000_000 and j['gain']==1.25
        assert old['starts']==j['starts'] and len(set(j['starts']))==20
    if smoke:
        saved=sys.path[:]
        try:
            from assess import check_source
            check_source()
        finally:
            sys.path[:]=saved
        from preflight import check_cues
        check_cues()
        print('Verified both Rapid arms',flush=True)

def verify_pair():
    states=[read(OUT/k/'state.json') for k in PLAN['order']]
    for field in ('initial','initial_norm','initial_adam_hash','common_rollout','first_rollout'):
        a,b=(s[field] for s in states)
        assert a==b and isinstance(a,str) and len(a)==64,field
    assert all(s['checkpoint_verified'] and s['steps']==2_000_000 for s in states)
    a,b=(read(OUT/'blind'/k/'verified.json') for k in PLAN['order'])
    assert a['initial_hashes']==b['initial_hashes'] and a['starts']==b['starts']
    return {field:states[0][field] for field in ('initial','initial_norm','initial_adam_hash','common_rollout','first_rollout')}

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
    which=phase.removeprefix('swap-')
    args={'train':['job.py',k],'score':['assess.py',k],'verify':['assess.py','--rescore',k,r['track']]}[which]
    if phase.startswith('swap-'):args.insert(1,'--swap')
    r['phase']=phase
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
    old=read(ROOT/'results/p6v2/blind'/PLAN['jobs'][k]['control']/'score.json')
    assert [x['initial_hash'] for x in old['rows']]==result['initial_hashes']
    assert [x['order'] for x in old['rows']]==[x['order'] for x in expected['rows']]
    for f in ['joint','walking','tracking','symptom_n','unscored','decision','passed','mae_m_s','response_m_s','trace_sha256']:
        r[f]=result[f]
    r.update(primary_ended=now())
def finish_swap(k,r):
    result=read(OUT/'swapped'/k/'verified.json')
    original=read(OUT/'blind'/k/'verified.json')
    for name in ['starts','initial_hashes']:
        assert result[name]==[original[name][i^1] for i in range(20)]
    r['swapped']={f:result[f] for f in ['joint','walking','tracking','symptom_n','unscored','decision','passed','mae_m_s','response_m_s','trace_sha256']}
    r.update(status='done',phase='done',ended=now())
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
                elif phase=='verify':
                    finish(k,r)
                    save(q)
                    active[k]=spawn(k,r,'swap-score')
                elif phase=='swap-score':active[k]=spawn(k,r,'swap-verify')
                else:finish_swap(k,r)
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
    if q['status']=='done':
        try:
            q['matched_hashes']=verify_pair()
            q['pairing_verified']=True
        except Exception as err:
            traceback.print_exc()
            q.update(status='failed',pairing_verified=False,error=repr(err))
    save(q)
    with (OUT/'results.json').open('x') as fp:json.dump(q,fp,indent=2)
if __name__=='__main__':main()
