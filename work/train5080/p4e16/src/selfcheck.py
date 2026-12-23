"""Unit tests for the pairing rules and the fixed three-slot schedule."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import DEV,SEEDS,STARTS,STAGES,eligible,outcome
import manage as m
def fixture(count=20,fault=False,panel=STARTS):
    cases=[dict(start=s,initial_hash=str(s),symptom=(fault if j<count else None),full=True,
        gait=j<count,post_speed=1.2,step_hz=5.5 if fault else 4.1,placement_m=.18 if fault else .34,
        heel_cm=5.5 if fault else 1.,hard_landing=False,fast_short=False,persistent_toe=fault,
        unloaded=.084 if fault else .003) for j,s in enumerate(panel)]
    return dict(walking=count,strict_walks=count,symptom_n=count if fault else 0,rows=cases)
if __name__=='__main__':
    assert sum(STAGES.values())*len(SEEDS)==198 and len(m.order)==24
    for group in ('Rapid','Flight','Toe'):
        source=fixture(18,True);source['dev']=fixture(16,True,DEV)
        assert eligible(source)
        assert outcome(group,fixture(16,True),fixture(16),source)['passed']
        assert not outcome(group,fixture(16,True),fixture(15),source)['passed']
        assert not outcome(group,fixture(20),fixture(20),source)['passed']
        unmatched=fixture()
        for x in unmatched['rows'][:11]:x['post_speed']=1.50
        assert not outcome(group,fixture(20,True),unmatched,source)['passed']
    source['dev']=fixture(13,True,DEV)
    assert not eligible(source)
    assert not outcome('Toe',fixture(20,True),fixture(20),source)['passed']
    assert not outcome('Flight',fixture(20,True),fixture(20,True))['passed']
    if sys.platform=='win32':
        m.verify()
        assert len(m.read(m.out/'probe.json'))==10
    print('Source, walking, pairing, zero-effect and schedule tests passed.')
