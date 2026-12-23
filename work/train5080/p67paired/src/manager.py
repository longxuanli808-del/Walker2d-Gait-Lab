"""Phase 6 matched fits with Phase 7 verification and per-direction reporting."""
from pathlib import Path
from datetime import datetime, timezone
import json, sys, os, subprocess, time, traceback, hashlib
import psutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'results/p67paired'
LOG=ROOT/'logs/p67paired'
sys.path.insert(0,str(HERE))
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(path):return json.loads(path.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
PLAN=read(HERE/'plan.json')
def check(smoke):
    from job import verify_manifest
    verify_manifest()
    import re
    from report import finalize
    from speed_task import validate
    assert len(PLAN['jobs'])==len(PLAN['order'])==8 and set(PLAN['jobs'])==set(PLAN['order']) and PLAN['parallelism']==3
    assert [PLAN['jobs'][k]['track'] for k in PLAN['order']]==['Rapid','Toe']*4
    tested=set()
    assert not any(OUT.iterdir()) and not any((ROOT/'checkpoints/p67paired').iterdir())
    assert psutil.virtual_memory().available>7*2**30 and psutil.disk_usage(str(ROOT)).free>3*2**30
    for x in (OUT,LOG,ROOT/'checkpoints/p67paired'):
        assert not any(q.is_junction() or q.is_symlink() for q in (x,*x.parents))
    if smoke:
        saved=sys.path[:]
        try:
            from assess import check_source
            check_source()
        finally:
            sys.path[:]=saved
        from preflight import check_cues
    for k,j in PLAN['jobs'].items():
        t=j['track']
        ref=read(HERE/'origins.json')[{'Flight':'F1','Rapid':'R3','Toe':'T1'}[t]]
        assert all(sha((ROOT/ref['path']).with_suffix(s))==ref[f] for s,f in [('.zip','model'),('.pkl','norm')])
        assert re.fullmatch('[a-f0-9]{24}',k)
        seed,gain,first,total=(710002,1.25,68010000,12000000) if t=='Rapid' else (840001,2.,68020000,10000000)
        assert j['variant']=='Paired' and j['total']==total and j['seed']==seed and j['gain']==gain
        assert j['starts']==list(range(first,first+20))
        edit=validate(j['edit'])
        prior=ROOT/'results/p6v2'
        assert read(prior/j['control']/'state.json')['status']=='done'
        assert not set(read(prior/'blind'/j['control']/'score.json')['starts']).intersection(j['starts'])
        signature=t,edit['speed_weight'],edit['motion_weight']
        if smoke and signature not in tested:
            check_cues(j,prior)
            tested.add(signature)
    if smoke:print('Checked all eight assignments and',len(tested),'distinct reward configurations',flush=True)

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
    assert result['starts']==all_starts and sha(OUT/'blind'/k/'score.json')==result['score_hash']
    assert [x['order'] for x in expected['rows']]==[i%2 for i in range(20)]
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
    from report import finalize
    q['reports']={}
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
        for track in ('Rapid','Toe'):
            ids=[key for key,j in jobs.items() if j['track']==track]
            if track in q['reports'] or not all(jobs[key]['status']=='done' for key in ids):continue
            try:
                states=[read(OUT/key/'state.json') for key in ids]
                for field in ('initial','initial_adam_hash','initial_norm','common_rollout'):
                    assert len({s[field] for s in states})==1,field
                if track=='Rapid':assert all(s['restart_verified'] for s in states)
                assert sha(HERE/'assignment.json')==read(HERE/'manifest.json')['assignment.json']
                assignment=read(HERE/'assignment.json')
                assert sorted(assignment[key] for key in ids)==list('CFHU')
                finalize(OUT,track,jobs,assignment)
                q['reports'][track]='verified'
            except Exception as err:
                traceback.print_exc()
                q['reports'][track]='failed '+repr(err)
        for k,r in jobs.items():
            if len(active)>=q['parallelism']:break
            if r['status']=='waiting':
                try:active[k]=spawn(k,r,'train')
                except Exception as err:r.update(status='failed',ended=now(),error=repr(err))
        save(q)
        if not active:break
        time.sleep(2)
    q.update(ended=now(),status='done' if all(x['status']=='done' for x in jobs.values()) and q['reports']==dict(Rapid='verified',Toe='verified') else 'failed')
    save(q)
    with (OUT/'results.json').open('x') as fp:json.dump(q,fp,indent=2)
if __name__=='__main__':main()
