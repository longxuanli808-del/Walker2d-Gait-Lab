"""Check prior decisions and adverse examples before any new fit is started."""
from copy import deepcopy
import sys, json, zipfile
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from compare import prepare, outcome, TRACK, ARMS, SEEDS, PANELS, STEPS, BASIC
import manage

def history(version,path):
    key=f'p4e{version}/{path}/score.json'
    if sys.platform=='win32':return manage.read(manage.ROOT/'results'/key)
    with zipfile.ZipFile(base.parents[1]/f'p4e{version}'/'Verified-Results.zip') as archive:
        return json.loads(archive.read('results/'+key))

def test():
    expected={(s,t) for name,arms in ARMS.items() for s in SEEDS[name] for t in arms}
    assert set(manage.ORDER).isdisjoint(manage.PRIOR)
    assert set(manage.ORDER+manage.PRIOR)==expected
    assert len(manage.ORDER)==12 and sum(STEPS[t] for s,t in manage.ORDER)==84000000
    assert len({TRACK[t] for s,t in manage.ORDER[:3]})==3
    jobs={f'{s}-{t}':dict(status='done') for s,t in manage.ORDER}
    jobs[manage.GATE]['status']='waiting'
    assert manage.next_job(jobs) is None
    jobs['820001-T0']['eligible']=True
    assert manage.next_job(jobs)==manage.GATE
    source=prepare('Rapid',history(17,'source/Rapid'))
    ctrl=prepare('Rapid',history(17,'710002/R0'))
    old=history(18,'710002/R2')
    assert old['walking']==14
    rep=prepare('Rapid',old)
    v=outcome('Rapid',ctrl,rep,source)
    assert v['passed'] and v['matched']==20 and v['hits']==[20,0]
    assert sum(not r['ground'] for r in rep['rows'])==6
    assert round((v['measures']['placement_m'][1]-v['measures']['placement_m'][0])*100,2)==6.44
    print('710002 legacy 14, independent 20, 20->0, gain 6.44 cm, passed.')
    assert outcome('Rapid',prepare('Rapid',history(17,'710001/R0')),rep,source)['status']=='no baseline'
    bad=deepcopy(rep)
    for r in bad['rows'][:5]:r['alternating']=False
    assert outcome('Rapid',ctrl,prepare('Rapid',bad),source)['status']=='gait failed'
    a=prepare('Toe',history(17,'720003/T0'))
    b=prepare('Toe',history(18,'720003/T1'))
    w=outcome('Toe',a,b)
    assert w['passed'] and w['measures']['fast_short']==[0,20] and w['hits']==[20,0]
    for r in b['rows']:r.update(ground=False,unloaded=.11)
    assert outcome('Toe',a,prepare('Toe',b))['passed']
    print('720003 toe passed despite 20 rapid steps flags. Bilateral failure check passed.')
    f=history(18,'810001/F0')
    g=history(18,'810001/F1')
    for panel in (f,g):
        for i,r in zip(PANELS['Flight'],panel['rows']):r['start']=i
        prepare('Flight',panel,True)
    assert outcome('Flight',f,g)['status']=='missed'
    for r in g['rows']:r.update(unloaded=.005,fast_short=True,persistent_toe=True)
    assert outcome('Flight',f,prepare('Flight',g))['passed']
    if sys.platform=='win32':
        src,ctl,records=manage.verify()
        assert len(ctl)==len(records)==4
        assert all('persistent_toe' in r for r in src['Rapid']['rows'] if r['gait'])
        assert records['730001-T0']['both_panels']
        print('Source weights and controls verified',list(ctl))
    print('Passed independent scoring, panel checks, queue size and conditional T1.')
if __name__=='__main__':test()
