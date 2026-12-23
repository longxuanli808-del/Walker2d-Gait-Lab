"""Design of the 4E.22 paired replication. All thresholds are frozen in compare19."""
from compare19 import score_panel, compare, outcome
SEEDS={'Rapid':(910101,911101,912101),'Toe':(920101,921101,922101),'Flight':(930101,931101,932101)}
ARMS={'Rapid':('R0','R3'),'Toe':('T0','T1'),'Flight':('F0','F1')}
TRACK={arm:k for k,arms in ARMS.items() for arm in arms}
STEPS={a:(4000000 if name=='Rapid' else 8000000) for a,name in TRACK.items()}
PANELS={k:range(i,i+20) for k,i in zip(SEEDS,(2910000,2920000,2930000))}
ORDER=[(910101,'R0'),(920101,'T0'),(930101,'F0'),(910101,'R3'),
       (921101,'T0'),(930101,'F1'),(920101,'T1'),(922101,'T0'),
       (931101,'F0'),(931101,'F1'),(921101,'T1'),(932101,'F0'),
       (932101,'F1'),(922101,'T1'),(911101,'R0'),(911101,'R3'),(912101,'R0'),(912101,'R3')]
def prepare(name,v):
    return score_panel(name,v,PANELS[name],True)
def assess(name,a,b,source):
    if b is None:
        assert name=='Toe' and not a['eligible']
        reason='gait failed' if a['walking']<16 else 'unscored' if a['unscored'] else 'no baseline'
        return dict(status=reason,walking_status='fail' if a['walking']<16 else 'unavailable',
                    walks=[a['walking'],None],passed=False,target_text='T1 skipped',secondary_text='-',
                    screened={k:a[k] for k in ('walking','symptom_n','unscored','eligible')})
    if name=='Rapid':
        return outcome(name,a,b,source=source)
    return compare(name,a,b)
def checks():
    assert len(ORDER)==len(set(ORDER))==18
    assert set(ORDER)=={(s,t) for name,seeds in SEEDS.items() for s in seeds for t in ARMS[name]}
    assert sum(STEPS[t] for _,t in ORDER)==120000000
    assert len({s+i for seeds in SEEDS.values() for s in seeds for i in range(128)})==9*128
    assert len({s for panel in PANELS.values() for s in panel})==60
