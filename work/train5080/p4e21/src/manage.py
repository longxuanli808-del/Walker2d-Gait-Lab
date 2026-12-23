"""Paired development screen for two independent toe baseline seeds."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,subprocess,sys,time,traceback,shutil
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))

from analyze import endpoint
ROOT=BASE.parents[1]
OUT,LOG,CK=[ROOT/f/'p4e21' for f in ('results','logs','checkpoints')]
ORDER=[(840001,'T1'),(842001,'T1')]
TRACK={'T1':'toe'}
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def log(*args):print(now(),*args,flush=True)
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def publish(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.writing')
    tmp.write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    for i in range(45):
        try:
            tmp.replace(p)
            return
        except PermissionError:
            if i==44:raise
            time.sleep(.04)

def verify():
    assert ROOT==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
    assert Path(sys.prefix).resolve()==ROOT/'.venv'
    assert not (OUT/'queue.json').exists()
    for path in (BASE,OUT,LOG,CK):
        assert not any(p.is_symlink() or p.is_junction() for p in (path,*path.parents))
    for s,_ in ORDER:
        assert not (OUT/str(s)).exists() and not (CK/str(s)).exists()
    manifest=read(BASE/'manifest.json')
    assert sha(ROOT/'requirements-lock.txt')==manifest['requirements']
    for name,h in manifest['files'].items():assert sha(BASE/name)==h,name

    assert shutil.disk_usage(ROOT).free>8*2**30
    ref=read(BASE/'references.json')
    assert set(ref)=={str(s) for s,_ in ORDER}
    prev=ROOT/'training/p4e20'
    assert sha(prev/'compare19.py')==sha(BASE/'compare19.py')
    for name in ('measures.py','stride.py','detector.py','rules.json','heel.py','base_reward.py','sensors.py','bilateral.py'):
        assert sha(BASE/'toe'/name)==sha(prev/'toe'/name),name
    assert sha(BASE/'toe/toe_reward.py')==sha(ROOT/'training/p4e19/toe/toe_reward.py')
    controls={}
    from compare19 import score_panel
    from analyze import DEV
    for seed,pins in ref.items():
        base=ROOT/'results/p4e20'/seed/'T0'
        assert not any(p.is_symlink() or p.is_junction() for p in (base,*base.parents))
        for name,h in pins.items():assert sha(base/name)==h,(seed,name)
        before=read(base/'state.json')
        assert before['status']=='done' and before['steps']==8000000
        cfg=read(base/'config.json')
        assert cfg['seed']==cfg['reset_base']==int(seed) and cfg['eval_starts']==list(DEV)
        score=read(base/'score.json')
        assert sha(base/'trajectories.npz')==score['trace_sha256']
        assert score['checkpoint']==before['checkpoints'][-1]
        assert score['steps']==8000000 and score['seed']==int(seed)
        assert score_panel('Toe',score,DEV,True)['eligible']
        assert score['walking']==score['symptom_n']==20
        controls[seed]=score
    return controls
def submit(s,t):
    cmd=[sys.executable,'-I','-B','-X','utf8','-u',str(BASE/TRACK[t].lower()/'job.py'),t,str(s)]
    with (LOG/f'{s}-{t}.log').open('xb') as f:
        return subprocess.Popen(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,close_fds=True)

def final_score(row):
    s,t=row['seed'],row['stage']
    dest=OUT/str(s)/t
    d=read(dest/'state.json')
    assert d['steps']==row['total'] and d['status']=='done'
    ref=read(dest/'checkpoints.json')[-1]
    assert ref['steps']==row['total']
    for ext,k in [('zip','model'),('pkl','norm')]:
        assert sha(CK/str(s)/t/f"step-{row['total']}.{ext}")==ref[k]
    score=read(dest/'score.json')
    assert score['checkpoint']==ref and score['stage']==t and score['seed']==s

    assert score['trace_sha256']==sha(dest/'trajectories.npz')
    cfg=read(dest/'config.json')
    assert cfg['seed']==s and cfg['steps']==8000000 and cfg['envs']==128 and cfg['restart_at']==2000000
    assert cfg['lr']==.0003 and cfg['batch_size']==256 and cfg['epochs']==10
    assert d['iterations']==1252
    base=ROOT/'results/p4e20'/str(s)/'T0'
    old=read(base/'state.json')
    for k in ['initial','first_rollout','reset_base']:assert d[k]==old[k],(s,k)
    original=read(base/'config.json')
    for k in ('seed','reset_base','task','lr','workers','envs','steps','cpu','rollout','epochs','batch_size','mlp','eval_starts','policy','lock','versions'):
        assert cfg[k]==original[k],(s,k)
    assert d['restart_weights']==d['checkpoints'][1]['weights']
    assert cfg['reward_sha256']==sha(BASE/'toe/toe_reward.py')
    row.update(ended=now(),status='done',initial=d['initial'],walking=score['walking'],hits=score['symptom_n'])
    return score

def main():
    import psutil
    controls=verify()
    if sys.argv[1:]==['--check']:
        print('Two jobs verified. Archive and scoring hashes match. No training started.')
        return
    assert not sys.argv[1:]
    jobs={f'{s}-{t}':dict(seed=s,stage=t,total=8000000,status='waiting') for s,t in ORDER}
    q=dict(start=now(),status='running',pid=os.getpid(),parallelism=2,planned_steps=16000000,
           jobs=jobs,cases={},manifest=sha(BASE/'manifest.json'),min_free_ram_gib=psutil.virtual_memory().available/2**30)
    active={}
    def save():
        q['updated']=now()
        publish(OUT/'queue.json',q)
    def fail(j,msg):
        jobs[j].update(status='failed',error=msg,ended=now())
        log(j,'failed',msg)
    save()
    while True:
        for j,p in list(active.items()):
            rc=p.poll()
            if rc is None:continue
            del active[j]
            try:
                if rc:raise RuntimeError(f'Exit {rc}. Check logs/p4e21/{j}.log')

                row=jobs[j]
                score=final_score(row)
                decision=endpoint(row['stage'],row['seed'],score,controls)
                row['result']=decision['result']
                q['cases'][j]=decision
                publish(OUT/str(row['seed'])/'decision.json',decision)
                log(j,'completed',row['result'])
            except Exception:fail(j,traceback.format_exc()[-1400:])
        q['min_free_ram_gib']=min(q['min_free_ram_gib'],psutil.virtual_memory().available/2**30)
        q.pop('capacity_wait',None)
        while len(active)<2:
            j=next((k for k,x in jobs.items() if x['status']=='waiting'),None)
            if j is None:break
            if psutil.virtual_memory().available<4*2**30 or shutil.disk_usage(ROOT).free<4*2**30:
                q['capacity_wait']='Waiting for available RAM or disk space'
                break
            row=jobs[j]
            try:
                proc=submit(row['seed'],row['stage'])
                active[j]=proc
                row.update(status='running',started=now(),pid=proc.pid)
                log(j,'started',proc.pid)
            except Exception:fail(j,traceback.format_exc()[-1400:])
        save()
        if not active and not any(r['status']=='waiting' for r in jobs.values()):break
        time.sleep(2)

    q['status']='done' if len(q['cases'])==2 else 'review'
    q['actual_steps']=sum(j['total'] for j in jobs.values() if j['status']=='done')
    q['ended']=now()
    save()
    publish(OUT/'results.json',q)
    log(q['status'],q['actual_steps'],'Development comparisons only.')
if __name__=='__main__':main()
