"""Phase 4 replication. Fixed endpoints, matched by reset and gait before scoring."""
from statistics import mean
import math
SEEDS=(610001,610002,610003)
STAGES={'B':8,'C':8,'H':10,'V3':8,'U':8,'V4':8,'F0':8,'F1':8}
PAIRS={'Rapid':('B','C'),'Toe':('U','V4'),'Flight':('F0','F1')}
STARTS=range(1610000,1610020)
DEV=range(1620000,1620020)

def validate(score,panel=STARTS):
    a=sorted(score['rows'],key=lambda r:r['start'])
    assert [x['start'] for x in a]==list(panel)
    assert len({x['initial_hash'] for x in a})==20
    valid=[x for x in a if x['gait']]
    assert score['walking']==len(valid)
    assert all(x['full'] and x['symptom'] is not None and math.isfinite(x['post_speed'])
               and 0<=x['unloaded']<=1 for x in valid)
    assert score['symptom_n']==sum(bool(x['symptom']) for x in valid)
    assert score['strict_walks']==sum(x['unloaded']<=.10 for x in valid)
    return a

def eligible(score):
    validate(score)
    validate(score['dev'],DEV)
    return (score['dev']['walking']>=16 and score['walking']>=16 and
            score['symptom_n']*10>=3*score['walking'])

def compare(name,a,b):
    x,y=validate(a),validate(b)
    assert [r['initial_hash'] for r in x]==[r['initial_hash'] for r in y]
    pairs=[(u,v) for u,v in zip(x,y) if u['gait'] and v['gait'] and abs(u['post_speed']-v['post_speed'])<=.20]
    n=len(pairs)
    hits=[sum(p[i]['symptom'] for p in pairs) for i in (0,1)]
    tests=dict(reference_walk=a['walking']>=16,repair_walk=b['walking']>=16,strict_repair=b['strict_walks']>=16,
               enough_pairs=n>=10)
    def means(key):
        return [mean(p[i][key] for p in pairs) for i in (0,1)] if n else [None,None]
    measures={k:means(k) for k in ('post_speed','unloaded','step_hz','placement_m')}
    def gap(k):
        u,v=measures[k]
        return v-u
    added=[u['start'] for u,v in pairs if v['hard_landing'] and not u['hard_landing']]
    if name=='Flight':
        u,v=measures['unloaded']
        measures.update(drop_pp=100*(u-v) if n else None,relative_drop=(u-v)/u if n and u>0 else None)
        tests.update(absolute_drop=bool(n and u-v>=.05-1e-12),
                     relative_drop=bool(n and u>0 and v<=.5*u+1e-12))
    else:
        tests.update(baseline_present=10*a['symptom_n']>=3*a['walking']>0,
                     matched_baseline=10*hits[0]>=3*n>0,matched_repair=bool(n and 10*hits[1]<=n),
                     no_new_impacts=bool(n and not added))
        if name=='Rapid':
            tests.update(cadence_drop=bool(n and gap('step_hz')<=-.5),lead_gain=bool(n and gap('placement_m')>=.05))
        else:
            measures['heel_cm']=means('heel_cm')
    for k in ('fast_short','persistent_toe','hard_landing'):
        if n and all(v.get(k) is not None and u.get(k) is not None for u,v in pairs):
            measures[k]=[sum(p[i][k] for p in pairs) for i in (0,1)]
            measures[k+'_returns']=[sum(not u[k] and v[k] for u,v in pairs),sum(not u[k] for u,v in pairs)]
    return dict(walks=[a['walking'],b['walking']],strict=[a['strict_walks'],b['strict_walks']],
                hits=hits if n else [None,None],matched=n,matched_starts=[u['start'] for u,v in pairs],
                measures=measures,new_impacts=added,tests=tests,passed=all(tests.values()))

def outcome(key,a,b,source=None):
    report=compare(key,a,b)
    if key=='Toe':
        report['source_to_repair']=compare('Toe',source,b)
        report['source_to_control']=compare('Toe',source,a)
        report['tests']['eligible_source']=eligible(source)
        report['tests']['resolved_vs_source']=report['source_to_repair']['passed']
        report['passed']=all(report['tests'].values())
    report['status']='passed' if report['passed'] else 'missed'
    return report
