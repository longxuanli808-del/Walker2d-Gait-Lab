"""Secondary descriptive analysis of the 12 archived Phase 7 endpoints. Stdlib only."""
from pathlib import Path
from statistics import mean, median
from hashlib import sha256
from collections import Counter
import csv, json, math
from html import escape as esc

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]/'outputs'/'Train5080'
OUT=BASE/'Phase7-Continuous'
OUT.mkdir(exist_ok=True)
ARMS='UCHF'
PAIRS=['FC','FH','CU','FU','HU','HC']
SOURCES={'Rapid':(710002,12000000),'Toe':(840001,10000000),'Flight':(830002,10000000)}
NAMES={'Rapid':'Rapid short steps','Toe':'Persistent toe support','Flight':'Excessive flight'}
# source key, exported name, multiplier, chart name, unit, precision, plotting extent for differences
M={
 'Rapid':[('step_hz','cadence_hz',1,'Step frequency','Hz',3,.25),
          ('placement_m','placement_cm',100,'Foot separation at landing','cm',2,4)],
 'Toe':[('heel_cm','loaded_heel_cm',1,'Heel height under load','cm',3,.5),
        ('heel_high_fraction','high_heel_pct',100,'Loaded samples above 5 cm','%',2,12),
        ('no_lower','missed_lowering_pct',100,'Stances without lowering','%',2,6)],
 'Flight':[('unloaded','unsupported_pct',100,'Time without support','%',3,3),
           ('peak_unloaded_s','longest_ms',1000,'Longest unsupported interval','ms',2,100)]}
get=lambda path:json.loads(path.read_bytes())
def csvout(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        for r in rows:writer.writerow({k:round(v,9) if isinstance(v,float) else v for k,v in r.items()})
def event(t,x):
    if t=='Rapid':return x['step_hz']>5 and x['placement_m']<.30
    if t=='Toe':return x['no_lower']>=.80
    return x['unloaded']>.10
def reasons(t,x):
    if x['gait']:return ''
    if x['terminated']:return 'fall'
    keys=['pace','upright','balanced','alternating','low_slip','drag_ok','period_ok','lead_ok','symmetry_ok','clearance_ok']
    if t=='Flight':keys.append('ground')
    return '|'.join(k for k in keys if not x[k]) or x['reason']
R={}; summary=[]; evaluations=[]; contrasts=[]; ledger=[]
for t,(seed,budget) in SOURCES.items():
    R[t]={}
    for a,f in zip(ARMS,'3241'):
        path=BASE/(f'Phase6-Next/Flight-{f}' if t=='Flight' else f'Phase67-Paired/{t}-{a}')
        record=get(path/'score.json'); proof=get(path/'verified.json')
        digest=sha256((path/'score.json').read_bytes()).hexdigest()
        assert digest==proof['score_hash'] and record['track']==t
        st=get(path/('training.json' if t=='Flight' else 'state.json'))
        assert st['seed']==seed and st['steps']==budget and st['checkpoint_verified']
        weights=(st['checkpoint'] if t=='Flight' else st['checkpoints'][-1])['weights']
        rows=record['rows']
        assert len(rows)==len(set(record['starts']))==len(set(proof['initial_hashes']))==20
        assert [r['initial_hash'] for r in rows]==proof['initial_hashes']
        assert [r['start'] for r in rows]==record['starts']==proof['starts']
        assert [r['order'] for r in rows]==[0,1]*10
        for k in ['walking','tracking','joint','symptom_n','unscored','trace_sha256','falls']:assert proof[k]==record[k],(t,a,k)
        if a!='U':
            assert all((r['start'],r['order'],r['initial_hash'])==(u['start'],u['order'],u['initial_hash']) for r,u in zip(rows,R[t]['U']))
        R[t][a]=rows
        valid=[r for r in rows if r['gait']]
        assert len(valid)==proof['walking'] and sum(x['terminated'] for x in rows)==proof['falls']
        assert sum(x['joint'] for x in rows)==proof['joint']
        assert sum(x['symptom'] is True for x in valid)==proof['symptom_n']
        assert proof['unscored']==0
        entry=dict(case=t,arm=a,seed=seed,new_steps=budget,valid=len(valid),falls=proof['falls'],other_invalid=20-len(valid)-proof['falls'],
                   joint=proof['joint'],target_events=proof['symptom_n'],decision=proof['decision'],passed=proof['passed'])
        for x in rows:
            if x['gait']:
                assert x['symptom'] is event(t,x)
                assert x['joint']==(x['symptom'] is False and x['mae_m_s']<=.15 and x['response_m_s']>=.15)
            else:assert not x['joint'] and x['symptom'] is None
            trial=dict(case=t,arm=a,seed=seed,start=x['start'],order='fast-first' if x['order'] else 'slow-first',
                full=x['full'],gait=x['gait'],failure=reasons(t,x),target_event=x['symptom'],joint=x['joint'],
                speed_mae_m_s=x.get('mae_m_s'),speed_gap_m_s=x.get('response_m_s'))
            for k,key,m,*_ in M[t]:
                val=x.get(k)
                trial[key]=val*m if val is not None else None
                if x['gait']:assert val is not None and math.isfinite(val)
            trial['initial_hash']=x['initial_hash']
            evaluations.append(trial)
        for k,key,m,*_ in M[t]:
            vals=[x[k]*m for x in valid]
            for tag,fn in [('mean',mean),('median',median),('min',min),('max',max)]:entry[key+'_'+tag]=fn(vals)
        summary.append(entry)
        ledger.append(dict(case=t,arm=a,folder=str(path.relative_to(BASE)),score_sha256=digest,
                           trajectory_sha256=proof['trace_sha256'],policy_sha256=weights))
    for pair in PAIRS:
        first,ref=pair
        pairs=[(x,y) for x,y in zip(R[t][first],R[t][ref]) if x['gait'] and y['gait']]
        for k,key,m,name,unit,dp,extent in M[t]:
            for order in [None,0,1]:
                matched=[(x,y) for x,y in pairs if order is None or x['order']==order]
                left=[x[k]*m for x,y in matched];right=[y[k]*m for x,y in matched]
                diff=[u-v for u,v in zip(left,right)]
                delunit='pp' if unit=='%' else unit
                contrasts.append(dict(case=t,contrast=first+'-'+ref,order={None:'both',0:'slow-first',1:'fast-first'}[order],
                    metric=key,paired_valid=len(matched),excluded=20-len(matched) if order is None else 10-len(matched),
                    reference_mean=mean(right),comparison_mean=mean(left),unit=unit,mean_change=mean(diff),delta_unit=delunit,
                    median_change=median(diff),min_change=min(diff),max_change=max(diff),
                    higher=sum(d>0 for d in diff),same=diff.count(0),lower=sum(d<0 for d in diff)))
                if order is None:print(t,pair,key,len(pairs),*[round(v,5) for v in (mean(right),mean(left),mean(diff),median(diff),min(diff),max(diff))])
                assert max(map(abs,diff))<=extent
    for a in ('CH','CF','HF') if t=='Rapid' else ('HF',):
        assert R[t][a[0]]==R[t][a[1]]
        for col in ('trajectory_sha256','policy_sha256'):
            assert len({r[col] for r in ledger if r['case']==t and r['arm'] in a})==1
assert len(evaluations)==240 and sum(r['gait'] for r in evaluations)==214
assert len({r['trajectory_sha256'] for r in ledger})==8
assert sum(r['falls'] for r in summary)==9 and sum(r['other_invalid'] for r in summary)==17
assert sum(r['target_events'] for r in summary)==0
assert [(r['arm'],r['start']) for r in evaluations if r['case']=='Flight' and (r['unsupported_pct'] or 0)>10]==[('H',66030017),('F',66030017)]
for a in 'HF':
    r=R['Flight'][a][17]
    assert not r['gait'] and not r['symmetry_ok'] and r['symptom'] is None and r['peak_unloaded_s']==.178
assert all(x['step_hz']<3.4 and x['placement_m']<.30 for x in R['Rapid']['F'] if x['gait'])
assert [x['start'] for x in R['Toe']['F'] if x['gait'] and x['no_lower']>0]==[68020015,68020016]
for a in 'CF':
    full=[r for r in R['Flight'][a] if r['full'] and R['Flight']['F'][r['start']-66030000]['full']]
    print('Flight complete diagnostic',a,len(full),mean(x['unloaded'] for x in full)*100,mean(x['peak_unloaded_s'] for x in full)*1000)
csvout('Trials.csv',evaluations)
csvout('Paired-changes.csv',contrasts)
csvout('Arms.csv',summary)
csvout('Sources.csv',ledger)
if (HERE/'render.py').exists():
    exec(compile((HERE/'render.py').read_bytes(),'render.py','exec'))
