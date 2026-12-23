"""Post hoc analysis of archived Walker2d results. No connection or training required."""
from pathlib import Path
from statistics import mean
import csv, hashlib, json, sys, zipfile

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'outputs/Train5080/Phase4E18'
sys.path.insert(0,str(HERE/'src'))
from compare import outcome, PANELS, TOE_DEV
archives={i:zipfile.ZipFile(HERE.parent/f'p4e{i}/Verified-Results.zip') for i in (17,18)}
def read(i,k):
    return json.loads(archives[i].read(f'results/p4e{i}/{k}.json'))
def score(i,k):
    return read(i,k+'/score')
q=read(18,'results')
assert q['manifest']==hashlib.sha256((HERE/'src/manifest.json').read_bytes()).hexdigest()
assert hashlib.sha256((HERE/'src/compare.py').read_bytes()).hexdigest()==json.loads((HERE/'src/manifest.json').read_bytes())['files']['compare.py']
for k,d in json.loads((HERE/'src/references.json').read_bytes()).items():
    assert hashlib.sha256(archives[17].read('results/p4e17/'+k)).hexdigest()==d
checks='full eligible pace upright balanced alternating low_slip drag_ok period_ok lead_ok symmetry_ok clearance_ok'.split()
def independent_walk(r):
    return all(r[k] for k in checks)
def row_index(panel,starts):
    ix={r['start']:r for r in panel['rows']}
    assert sorted(ix)==list(starts) and len(panel['rows'])==20
    return ix
def comparison(name,ref,rep,starts):
    a,b=row_index(ref,starts),row_index(rep,starts)
    for i in starts:
        assert a[i]['initial_hash']==b[i]['initial_hash']
    def valid(r):
        common=independent_walk(r)
        assert r['gait']==(common and r['ground'])
        return common and (name!='Flight' or r['ground'])
    valid_rows=[[r for r in ix.values() if valid(r)] for ix in (a,b)]
    counts=[len(t) for t in valid_rows]
    pairs=[(a[i],b[i]) for i in starts if valid(a[i]) and valid(b[i]) and abs(a[i]['post_speed']-b[i]['post_speed'])<=.20]
    n=len(pairs)
    assert n>0
    def avg(key):
        return [mean(p[j][key] for p in pairs) for j in (0,1)]
    def hits(key):
        assert all(r[key] is not None for p in pairs for r in p)
        return [sum(int(p[j][key]) for p in pairs) for j in (0,1)]
    u,v=avg('unloaded')
    c,d=avg('step_hz')
    x,y=avg('placement_m')
    tests=dict(walking=min(counts)>=16,matching=n>=10)
    m=dict(control_walks=counts[0],repair_walks=counts[1],pairs=n,control_hz=c,repair_hz=d,
           control_separation_cm=100*x,repair_separation_cm=100*y,gain_cm=100*(y-x),
           control_unsupported_pct=100*u,repair_unsupported_pct=100*v,
           control_rapid=hits('fast_short')[0],repair_rapid=hits('fast_short')[1])
    if name=='Flight':
        tests.update(strict_repair=sum(r['unloaded']<=.10 for r in valid_rows[1])>=16,
                     absolute_drop=u-v>=.05-1e-12,relative_drop=u>0 and v<=.5*u+1e-12)
    else:
        event='fast_short' if name=='Rapid' else 'persistent_toe'
        for t in valid_rows:
            for r in t:
                assert r[event] is not None
                if name=='Rapid':assert r[event]==(r['step_hz']>5 and r['placement_m']<.30)
                else:assert r[event]==(r['no_lower']>=.80)
        h0,h1=hits(event)
        m.update(control_toe=h0 if name=='Toe' else '',repair_toe=h1 if name=='Toe' else '')
        tests.update(baseline=sum(r[event] for r in valid_rows[0])>=.30*counts[0],
                     matched_baseline=h0>=.30*n,residual=h1<=.10*n,
                     no_new_impacts=not any(v['hard_landing'] and not u['hard_landing'] for u,v in pairs))
        if name=='Rapid':
            tests.update(cadence=c-d>=.50,separation=y-x>=.05)
    m['missed_checks']=', '.join(k for k,ok in tests.items() if not ok)
    return m
rows=[]
for key,original in sorted(q['cases'].items()):
    s,name=key.split('-')
    arm0,arm1=[i.split('-')[1] for i in original['arms']]
    a=score(18 if name=='Flight' else 17,f'{s}/{arm0}')
    b=score(18,f'{s}/{arm1}')
    source=score(17 if name=='Rapid' else 18,f'source/{name}') if name!='Toe' else None
    frozen=outcome(name,a,b,source)
    assert all(original[k]==v for k,v in frozen.items())
    v=comparison(name,a,b,PANELS[name])
    source_checks=''
    if name=='Rapid':
        src=comparison(name,source,b,PANELS[name])
        source_checks=src['missed_checks']
        print(s,'vs source',src['control_hz']-src['repair_hz'],src['gain_cm'],source_checks)
    if name=='Toe':
        dev=comparison(name,a['dev'],b['dev'],TOE_DEV)
        print('Toe supplementary',dev)
    if name=='Flight':
        assert original['matched']==v['pairs'] and original['passed']==(not v['missed_checks'])
    decision='Met' if not (source_checks or v['missed_checks']) else 'Missed'
    if 'baseline' in v['missed_checks']:decision='Symptom absent in control'
    rows.append(dict(track=name,seed=s,original=original['status'],post_hoc=decision,**v,source_missed_checks=source_checks))
    print(s,decision,v['pairs'],v['gain_cm'],v['missed_checks'])
assert len(rows)==7
with (OUT/'Independent-Review.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
    writer.writeheader()
    writer.writerows(rows)
