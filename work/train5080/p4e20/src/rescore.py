"""Offline, read-only replay of the archived Phase 3 and 4 position and contact traces."""
from pathlib import Path
import hashlib, os, sys, json, csv, io
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
BASE=Path(__file__).resolve().parent
sys.path[:0]=[str(BASE),str(BASE/'flight')]
from compare19 import BASIC,compare,score_panel
import numpy as np
import measures, legacy_measures, detector, heel
ROOT=BASE.parents[1]
DATA=ROOT/'results'
OUT=DATA/'p4e20'/'audit'
FIELDS='start initial_hash full seconds eligible post_speed unloaded tilt_deg unilateral minor switch_hz slip_fraction gait fast_short persistent_toe hard_landing heel_cm no_lower step_hz placement_m step_r step_l step_asym lead_changes strikes_r strikes_l clear_r clear_l period_cv forward_share_r forward_share_l'.split()
def read(f):return json.loads(f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def normalize(x):
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x))
def replay(path):
    fn=DATA/path
    assert not any(f.is_symlink() or getattr(f,'is_junction',lambda:False)() for f in [fn,fn.with_suffix('.json'),*fn.parents])
    meta=read(fn.with_suffix('.json'))
    assert meta['sha256']==sha(fn),path
    rows=[]
    with np.load(fn,allow_pickle=False) as data:
        for ep in sorted(meta['episodes'],key=lambda e:e['start']):
            k=str(ep['start'])
            q,z=data['p'+k],data['f'+k]
            base={**ep,**detector.evaluate(ep,q,z,.05)}
            both={}
            for tag,method in [('prior',legacy_measures),('revised',measures)]:
                r=method.inspect_walk(dict(base),q,z,'reference')
                ok=all(r[a] for a in BASIC)
                if tag=='revised': assert r['basic_gait']==ok
                r['gait']=ok
                if ok:
                    assert ep['full'] and not r['unilateral'] and r['fast_short'] is not None
                    try:heel.inspect(r,q,z)
                    except ValueError as e:
                        if 'three complete usable stances' not in str(e):raise
                reasons=[f for f in BASIC[1:] if not r[f]] if ep['full'] else ['early']
                both[tag]=dict({k:r.get(k) for k in FIELDS},failed=' '.join(reasons),
                    **{flag:r.get(flag,False) for flag in BASIC})
            rows.append(both)
    assert len(rows)==len({r['prior']['start'] for r in rows})==len(meta['episodes'])
    return {'trace':path,'sha256':meta['sha256'],'seed':meta.get('train_seed'),'steps':meta.get('steps'),'rows':rows}

def panel(trace,tag,track):
    rows=[dict(r[tag]) for r in trace['rows']]
    return score_panel(track,dict(rows=rows),[r['start'] for r in rows])
def summarize(replays):
    out=[]; detailed=[]; global_stats=Counter()
    for t in replays:
        rows=t['rows']
        a=[x['prior'] for x in rows]; b=[x['revised'] for x in rows]
        passed=[r for r in b if r['gait']]
        gained=sum(bool(v['gait'] and not u['gait']) for u,v in zip(a,b))
        lost=sum(bool(u['gait'] and not v['gait']) for u,v in zip(a,b))
        counts=dict(trials=len(rows),prior=sum(x['gait'] for x in a),revised=len(passed),gained=gained,lost=lost,
            early=sum(not x['full'] for x in b),unilateral=sum(bool(x['unilateral']) for x in b),
            drag=sum(r['full'] and not r['drag_ok'] for r in b),
            rapid=sum(bool(x['fast_short']) for x in passed),toe=sum(bool(x['persistent_toe']) for x in passed),
            missing_toe=sum(x['persistent_toe'] is None for x in passed),
            over10=sum(x['unloaded']>.10 for x in passed))
        global_stats.update(counts)
        out.append(dict(trace=t['trace'],seed=t['seed'],steps=t['steps'],**counts,sha256=t['sha256']))
        for u,v in zip(a,b):
            detailed.append(dict(trace=t['trace'],old_walk=u['gait'],old_failures=u['failed'],
                                 old_hz=u['step_hz'],old_lead=u['placement_m'],**v))
    return dict(files=len(out),**global_stats),out,detailed

def pairs(replays):
    indexed={t['trace']:t for t in replays}
    def single(stem):
        hits=[r for k,r in indexed.items() if k.startswith(stem+'/') and ('/dev-' not in k and '/development.' not in k)]
        assert len(hits)==1,(stem,len(hits))
        return hits[0]
    cases={}
    def add(name,seed,t0,t1,version=''):
        case={}
        for tag in ['prior','revised']:
            a,b=[panel(single(t),tag,name) for t in [t0,t1]]
            r=compare(name,a,b)
            if name=='Rapid' and seed>700000:
                source=panel(single('p4e17/source/Rapid'),tag,name)
                sr=compare(name,source,b)
                r['tests']['resolved_vs_source']=sr['passed']
                if r['passed'] and not sr['passed']:r.update(status='missed',passed=False)
            case[tag]=r
        cases[f'{seed}-{name}'+version]=case
    for i in (1,2,3):
        s=610000+i
        add('Rapid',s,f'p4e16/{s}/B',f'p4e16/{s}/C')
        for v,s in [(16,610000+i),(18,810000+i),(19,830000+i)]:
            add('Flight',s,f'p4e{v}/{s}/F0',f'p4e{v}/{s}/F1')
        s=710000+i
        for j in (1,2,3):
            add('Rapid',s,f'p4e17/{s}/R0',f'p4e{16+j}/{s}/R{j}',f'-v{j}')
    add('Toe',610002,'p4e16/610002/U','p4e16/610002/V4')
    add('Toe',720003,'p4e17/720003/T0','p4e18/720003/T1')
    add('Toe',730001,'p4e18/diagnosis/Toe730001/endpoint','p4e19/730001/T1')
    for key,prev in read(DATA/'p4e19'/'results.json')['cases'].items():
        if key=='820001-Toe':
            assert panel(single('p4e19/820001/T0'),'prior','Toe')['symptom_n']==0
            continue
        result=cases[key+('-v3' if key.endswith('Rapid') else '')]['prior']
        for f in ['status','walks','matched','matched_starts','strict','hits','passed']:
            assert result[f]==prev[f],(key,f,result[f],prev[f])
    return cases

def encode(data):
    return json.dumps(data,default=normalize,allow_nan=False,separators=(',',':')).encode()
def save(f,data):
    path=OUT/f
    path.write_bytes(data)
    return sha(path)
def table(rows):
    tmp=io.StringIO()
    stream=csv.DictWriter(tmp,fieldnames=list(rows[0]),lineterminator='\n')
    stream.writeheader();stream.writerows(rows)
    return tmp.getvalue().encode()
def main():
    assert ROOT==Path('.') and os.environ['USERNAME'].lower()=='local_runner'
    assert not (OUT.parent/'queue.json').exists()
    OUT.mkdir(exist_ok=True)
    targets=sorted(f.relative_to(DATA).as_posix() for dr in DATA.iterdir() if dr.name.startswith(('p3','p4')) and dr.name!='p4e20' for f in dr.rglob('*.npz'))
    print('Archive trace files',len(targets),flush=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        raw=list(pool.map(replay,targets,chunksize=4))
    stats,panels,rows=summarize(raw)
    assert not any(r['gait'] and (not r['full'] or r['unilateral'] or not r['drag_ok'] or not r['balanced']) for r in rows)
    assessments=pairs(raw)
    controls={}
    for s in (830001,830002,830003):
        controls[str(s)]={arm:panel(next(t for t in raw if t['trace']==f'p4e19/{s}/{arm}/trajectories.npz'),'revised','Flight') for arm in ('F0','F1')}
    files={'panels.csv':table(panels),'trials.csv':table(rows),'paired.json':encode(assessments),'controls.json':encode(controls)}
    meta=dict(summary=stats,files={k:save(k,b) for k,b in files.items()},scope='All available Stage 3 and Stage 4 trace panels, including repeated evaluations',
        methods={p.name:sha(p) for p in [BASE/x for x in ('measures.py','stride.py','legacy_measures.py','legacy_stride.py','rescore.py','compare19.py')]+[BASE/'flight'/x for x in ('detector.py','heel.py','rules.json')]})
    save('index.json',encode(meta))
    print(stats)
    for k,c in assessments.items():
        if c['prior']['status']!=c['revised']['status'] or k.startswith(('71','83')):
            print(k,c['prior']['status'],c['revised']['status'],c['revised']['walks'],c['revised']['matched'])
if __name__=='__main__':main()
