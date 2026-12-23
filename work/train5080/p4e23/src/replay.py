"""Checkpoint diagnostics for the completed 4E.22 run. All output stays in 4E.23."""
from pathlib import Path
import hashlib,os,sys,json,subprocess,traceback,time
from datetime import datetime,timezone
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
B=Path(__file__).resolve().parent
ROOT=B.parents[1]
OLD=ROOT/'training/p4e22'
D=ROOT/'results/p4e23'
LOG=ROOT/'logs/p4e23'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def get(p):return json.loads(p.read_bytes())
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def save(f,x):
    tmp=f.with_suffix('.partial')
    tmp.write_text(json.dumps(x,indent=1,allow_nan=False)+'\n',encoding='utf8')
    tmp.replace(f)
targets=get(B/'targets.json')
tracks={'R':'rapid','T':'toe','F':'flight'}
def check():
    assert __debug__ and B==Path('./training/p4e23')
    assert os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==ROOT/'.venv'
    assert sha(OLD/'manifest.json')=='3bd4ae49e2f908d594d189e4d39bec8690a56fc7807f71962c55010e66af4ccd'
    assert all(sha(OLD/k)==h for k,h in get(OLD/'manifest.json')['files'].items())
    assert all(sha(B/k)==h for k,h in get(B/'manifest.json').items())
    assert len(targets)==17 and sum(len(x['cps']) for x in targets.values())==56
    for key,plan in targets.items():
        seed,arm=key.split('-')
        assert sha(ROOT/'results/p4e22'/seed/arm/'score.json')==plan['score']
        for cp in plan['cps']:
            path=ROOT/'checkpoints/p4e22'/seed/arm/('step-'+str(cp['steps']))
            for ext,k in [('.zip','model'),('.pkl','norm')]:
                f=path.with_suffix(ext)
                assert not any(p.is_symlink() or p.is_junction() for p in (f,*f.parents))
                assert sha(f)==cp[k],f
def worker(i):
    sys.path[:0]=[str(B),str(OLD/'flight')]
    import torch,gymnasium as gym
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
    from sample import TASK
    import rapid_eval,toe_eval,flight_eval
    for ix,(key,cp,final) in enumerate(items()):
        if ix%3!=i:continue
        seed,arm=key.split('-')
        name=tracks[arm[0]]
        ev={'rapid':rapid_eval,'toe':toe_eval,'flight':flight_eval}[name]
        score_dir=D/key/str(cp['steps'])
        score_dir.mkdir(parents=True,exist_ok=True)
        path=ROOT/'checkpoints/p4e22'/seed/arm/('step-'+str(cp['steps']))
        assert sha(path.with_suffix('.zip'))==cp['model'] and sha(path.with_suffix('.pkl'))==cp['norm']
        model=PPO.load(str(path.with_suffix('.zip')),device='cpu')
        assert model.num_timesteps==cp['steps']+(8000000 if name=='rapid' else 0)
        norm=VecNormalize.load(str(path.with_suffix('.pkl')),DummyVecEnv([lambda:gym.make(TASK)]))
        try:
            norm.training=norm.norm_reward=False
            extra=[ev.STARTS] if name=='toe' else []
            score=ev.capture(model,norm,arm,int(seed),cp,score_dir,*extra)
        finally:norm.close()
        if final:
            old=get(ROOT/'results/p4e22'/seed/arm/'score.json')
            assert score['rows']==old['rows'],key
        save(score_dir/'verified.json',dict(final=final,at=now(),steps=cp['steps'],key=key,walking=score['walking'],hits=score['symptom_n']))
        print(now(),key,cp['steps'],score['walking'],score['symptom_n'],flush=True)
def items():
    for key,t in targets.items():
        for cp in t['cps']:yield key,cp,cp==t['cps'][-1]
def run():
    import psutil
    check()
    if '--check' in sys.argv:return print('All 56 model and normalization pairs match the local archive.')
    assert psutil.virtual_memory().available>6*2**30
    start=now()
    def progress(status,error=None):
        verified=list(D.glob('*/*/verified.json'))
        state=dict(status=status,started=start,completed=len(verified),total=56,updated=now(),error=error)
        save(D/'progress.json',state)
        return state
    progress('running')
    procs=[]
    for i in range(3):
        with (LOG/f'worker-{i}.log').open('xb') as fp:
            procs.append(subprocess.Popen([sys.executable,'-I','-B','-X','utf8','-u',str(B/'replay.py'),str(i)],stdin=subprocess.DEVNULL,stdout=fp,stderr=subprocess.STDOUT))
    while any(p.poll() is None for p in procs):
        progress('running')
        time.sleep(2)
    assert [p.wait() for p in procs]==[0,0,0]
    assert len(list(D.glob('*/*/verified.json')))==56
    save(D/'results.json',progress('done'))
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]!='--check':worker(int(sys.argv[1]))
    else:
        try:run()
        except Exception:
            if '--check' not in sys.argv:save(D/'progress.json',dict(status='failed',updated=now(),completed=len(list(D.glob('*/*/verified.json'))),total=56,error=traceback.format_exc()))
            raise
