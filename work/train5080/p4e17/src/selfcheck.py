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
    assert not qualifies_flight(mock('Flight',frac=.03))
    assert not qualifies_flight(mock('Flight',n=15,frac=.12))
    assert outcome('Flight',mock('Flight',frac=.10),mock('Flight',frac=.05))['passed']
    assert not outcome('Flight',mock('Flight',frac=.08),mock('Flight',frac=.04))['passed']
    a=mock('Toe',6)
    a.update(dev=mock('Toe',6,panel=TOE_DEV),timeline=[],both_panels=True)
    assert outcome('Toe',a)['passed']
    a.update(dev=mock('Toe',5,panel=TOE_DEV),both_panels=False)
    assert not outcome('Toe',a)['passed']
    jobs={f'{s}-{t}':dict(status='waiting',total=STEPS[t]) for s,t in manage.ORDER+manage.GATED}
    assert len(jobs)==15 and sum(x['total'] for x in jobs.values())==96000000
    for key in ('710001-R0','720001-T0','730001-F0'):
        assert manage.next_job(jobs)==key
        jobs[key]['status']='running'
    jobs['730001-F0'].update(status='done',eligible=True)
    assert manage.next_job(jobs)=='730001-F1'
    if sys.platform=='win32':
        source=manage.verify()
        print('Rapid source recheck',source['walking'],source['symptom_n'])
    print('Endpoint fixtures, eligibility boundaries and job scheduling passed.')
if __name__=='__main__':test()
