"""Test the fixed screens with synthetic observations and check the source lock."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import *
import manage
def mock(name,hits=0,n=20,frac=.01,panel=None):
    starts=panel if panel is not None else PANELS[name]
    rows=[dict(start=s,initial_hash=str(s),gait=i<n,full=True,symptom=i<hits if i<n else None,
               persistent_toe=i<hits if i<n else None,unloaded=frac,post_speed=1.30,
               step_hz=5.5 if hits else 3,placement_m=.17 if hits else .35,hard_landing=False)
          for i,s in enumerate(starts)]
    return dict(walking=n,rows=rows,strict_walks=n if frac<=.10 else 0,symptom_n=hits,
                eligible=n>=16 and 10*hits>=3*n,unscored=0,fast_short_n=0,hard_landing_n=0)
def test():
    a,b=mock('Rapid',19),mock('Rapid')
    assert outcome('Rapid',a,b,a)['passed']
    assert not outcome('Rapid',b,b,a)['passed']
    assert not outcome('Rapid',a,mock('Rapid',0,15),a)['passed']
    b['rows'][0]['hard_landing']=True
    assert not outcome('Rapid',a,b,a)['passed']
    a,b=mock('Flight',frac=.10),mock('Flight',frac=.05)
    assert outcome('Flight',a,b,a)['passed']
    assert not outcome('Flight',mock('Flight',frac=.08),mock('Flight',frac=.04),a)['passed']
    assert not outcome('Flight',a,mock('Flight',n=15,frac=.02),a)['passed']
    a,b=mock('Toe',20),mock('Toe',2)
    a.update(dev=mock('Toe',20,panel=TOE_DEV),timeline=[])
    b.update(dev=mock('Toe',3,panel=TOE_DEV),timeline=[])
    t=outcome('Toe',a,b)
    assert t['passed'] and not t['development']['passed']
    b['rows'][-1]['symptom']=None
    b['unscored']=1
    assert not outcome('Toe',a,b)['passed']
    jobs={f'{s}-{t}':dict(status='waiting',total=STEPS[t]) for s,t in manage.ORDER}
    assert len(jobs)==len(manage.ORDER)==10 and sum(x['total'] for x in jobs.values())==44000000
    assert set(manage.ORDER)=={(s,t) for k,arms in ARMS.items() for t in arms for s in SEEDS[k]}
    for key in ('710001-R2','720003-T1','810001-F0'):
        assert manage.next_job(jobs)==key
        jobs[key]['status']='running'
    if sys.platform=='win32':
        src,ctl,records=manage.verify()
        assert len(ctl)==len(records)==4
        for j,v in records.items():
            name='Rapid' if j.endswith('R0') else 'Toe'
            assert not outcome(name,v,v,src.get(name))['passed']
        f=src['Flight']
        assert not outcome('Flight',f,f,f)['passed']
        print('Controls and source check passed.',list(ctl),f['walking'],f['unloaded'])
    print('Endpoint fixtures and scheduling passed. 10 new fits, 44M steps.')
if __name__=='__main__':test()
