"""Phase 4 replication. Fixed endpoints, matched by reset and gait before scoring."""
from statistics import mean
import math
ARMS = {'Rapid': ('R2',), 'Toe': ('T1',), 'Flight': ('F0','F1')}
TRACK = {a:k for k,stages in ARMS.items() for a in stages}
SEEDS = {'Rapid': (710001,710002,710003), 'Toe': (720003,), 'Flight': (810001,810002,810003)}
PANELS = {k:range(n,n+20) for k,n in zip(ARMS,(1710000,1720000,1810000))}
TOE_DEV = range(1721000,1721020)
STEPS = {a:(8000000 if a=='T1' else 4000000) for a in TRACK}

def validate(score,panel, allow_missing=False):
    a=sorted(score['rows'],key=lambda r:r['start'])
    assert [x['start'] for x in a]==list(panel)
    assert len({x['initial_hash'] for x in a})==20
    valid=[x for x in a if x['gait']]
    assert score['walking']==len(valid)
    assert all(x['full'] and (allow_missing or x['symptom'] is not None) and math.isfinite(x['post_speed'])
               and 0<=x['unloaded']<=1 for x in valid)
    assert score['symptom_n']==sum(bool(x['symptom']) for x in valid)
    assert score['strict_walks']==sum(x['unloaded']<=.10 for x in valid)
    return a

def compare(name,a,b,panel=None):
    panel=PANELS[name] if panel is None else panel
    x,y=(validate(s,panel,allow_missing=name=='Toe') for s in (a,b))
    assert [r['initial_hash'] for r in x]==[r['initial_hash'] for r in y]
    pairs=[(u,v) for u,v in zip(x,y) if u['gait'] and v['gait'] and abs(u['post_speed']-v['post_speed'])<=.20]
    n=len(pairs)
    hits=[sum(bool(p[i]['symptom']) for p in pairs) for i in (0,1)]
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
        if name=='Toe':
            unavailable=[sum(u['gait'] and u['symptom'] is None for u in rows) for rows in (x,y)]
            assert unavailable==[a['unscored'],b['unscored']]
            tests['measurable']=not any(unavailable)
            for k in ('heel_cm','no_lower'):
                if n and all(r.get(k) is not None for pair in pairs for r in pair):measures[k]=means(k)
            measures['unscored']=unavailable
            if any(unavailable):
                hits=[None,None]
                tests.update(matched_baseline=False,matched_repair=False)
        if name=='Rapid':
            tests.update(cadence_drop=bool(n and gap('step_hz')<=-.5),lead_gain=bool(n and gap('placement_m')>=.05))
    for k in ('fast_short','persistent_toe','hard_landing'):
        if n and all(v.get(k) is not None and u.get(k) is not None for u,v in pairs):
            measures[k]=[sum(p[i][k] for p in pairs) for i in (0,1)]
            measures[k+'_returns']=[sum(not u[k] and v[k] for u,v in pairs),sum(not u[k] for u,v in pairs)]
    return dict(walks=[a['walking'],b['walking']],strict=[a['strict_walks'],b['strict_walks']],
                hits=hits if n else [None,None],matched=n,matched_starts=[u['start'] for u,v in pairs],
                measures=measures,new_impacts=added,tests=tests,passed=all(tests.values()))


def outcome(name,a,b,source=None):
    q=compare(name,a,b)
    if name=='Toe':
        q['development']=compare(name,a['dev'],b['dev'],TOE_DEV)
        q['timeline']=b['timeline']
        assert not set(x['initial_hash'] for x in b['rows']).intersection(x['initial_hash'] for x in b['dev']['rows'])
    else:
        q['source_to_repair']=compare(name,source,b)
        q['source_to_control']=compare(name,source,a)
        if name=='Rapid':
            q['tests']['resolved_vs_source']=q['source_to_repair']['passed']
            q['passed']=all(q['tests'].values())
    q['status']='passed' if q['passed'] else 'missed'
    return q
