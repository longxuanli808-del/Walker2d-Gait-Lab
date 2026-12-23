"""Frozen design shared by screening and replication."""
from pathlib import Path
import os,sys,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_bytes())
def environment():
    assert __debug__ and not any(p.is_symlink() or p.is_junction() for p in (HERE,*HERE.parents))
    assert ROOT==Path('.') and HERE==ROOT/'training/p4e24'
    assert os.environ['USERNAME'].lower()=='local_runner' and Path(sys.prefix).resolve()==ROOT/'.venv'
    assert sha(ROOT/'requirements-lock.txt')=='aebcef0ffd6b4f13b8290ac6483762e1bc6ab574c4bae8f006bf035e583894b2'
    for f,h in read(HERE/'manifest.json').items():assert sha(HERE/f)==h,f
    prior=ROOT/'training/p4e22'
    assert sha(prior/'manifest.json')=='3bd4ae49e2f908d594d189e4d39bec8690a56fc7807f71962c55010e66af4ccd'
    old=read(prior/'manifest.json')['files']
    for k in ('bilateral','sensors','stride','heel','detector','measures','sample','base_reward'):
        assert sha(HERE/(k+'.py'))==old['flight/'+k+'.py']
    for k in ('gait_reward','placement','v3'):assert sha(HERE/(k+'.py'))==old['rapid/'+k+'.py']
    assert sha(HERE/'compare19.py')==old['compare19.py']
    assert sha(HERE/'rules.json')==old['flight/rules.json']
ARMS={'R0':('cadence0','gait_reward.py'),'RB':('exchange','base_reward.py'),'R3':('cadence3','v3.py'),
'T0':('cadence1','base_reward.py'),'T2':('heel2','toe2.py'),
'F0':('flight0','flight2.py'),'F1':('flight1','flight2.py'),'F2':('flight2','flight2.py')}
TRACK={k:{'R':'Rapid','T':'Toe','F':'Flight'}[k[0]] for k in ARMS}
NAMES=('Rapid','Toe','Flight')
SEEDS={n:{k:[(n*100000)+(i*10000)+s*1000+101 for s in range(2 if n==24 else 3)] for i,k in enumerate(NAMES,1)} for n in (24,25)}
START={n:{k:n*1000000+i*10000 for i,k in enumerate(NAMES,1)} for n in (24,25)}
STEPS={24:4000000,25:8000000}
def validate():
    ts=[s+i for v in SEEDS.values() for ss in v.values() for s in ss for i in range(128)]
    vs=[s+i for v in START.values() for s in v.values() for i in range(20)]
    assert len(set(ts+vs))==15*128+120
    assert set(TRACK.values())==set(NAMES)
def design(n,choice=None):
    stages={'Rapid':['R0','R3','RB'],'Toe':['T0','T2'],'Flight':['F0','F1','F2']}
    if n==25:
        assert choice['Rapid'] in ('R0','RB') and choice['Flight'] in ('F1','F2')
        stages['Rapid']=[choice['Rapid'],'R3']
        stages['Flight']=['F0',choice['Flight']]
    jobs={}; contrasts={}
    for i in range(2 if n==24 else 3):
        for j in range(3):
            for k in NAMES:
                if j>=len(stages[k]):continue
                s=SEEDS[n][k][i];arm=stages[k][j]
                jobs[f'{s}-{arm}']=dict(track=k,seed=s,stage=arm,status='waiting',total=STEPS[n])
        for k in NAMES:
            seq=stages[k];s=SEEDS[n][k][i]
            for x,y in [(seq[0],seq[1])]+([] if len(seq)==2 else [(seq[2],seq[1]) if k=='Rapid' else (seq[0],seq[2])]):
                contrasts[f'{s}-{x}-{y}']=[f'{s}-{x}',f'{s}-{y}']
    assert len(jobs)==(16 if n==24 else 18) and len(contrasts)==(10 if n==24 else 9)
    return jobs,contrasts

def select(q):
    # Rapid selection uses the two controls only. Flight selection uses development outcomes only.
    assert not q.get('failed') and len(q['cases'])==10
    rapid={};flight={}
    for a in ('R0','RB'):
        rows=[j for j in q['jobs'].values() if j['stage']==a]
        proper=[j for j in rows if j['walking']>=16 and j['hits']*10>=3*j['walking']]
        rapid[a]=[len(proper),sum(j['walking']>=16 for j in rows),sum(j['hits'] for j in proper),sum(j['walking'] for j in rows),int(a=='R0')]
    for a in ('F1','F2'):
        rs=[r for r in q['cases'].values() if r['arms'][1].endswith('-'+a)]
        ok=[r for r in rs if min(r['walks'])>=16 and r['matched']>=10 and r['strict'][1]>=16]
        flight[a]=[sum(r['passed'] for r in rs),len(ok),sum(r['measures']['drop_pp'] for r in ok),int(a=='F1')]
    return dict(Rapid=max(rapid,key=rapid.get),Toe='T2',Flight=max(flight,key=flight.get),
                rapid_ranks=rapid,flight_ranks=flight)
