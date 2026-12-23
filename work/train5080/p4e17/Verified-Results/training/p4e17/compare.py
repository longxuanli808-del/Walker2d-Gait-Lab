"""Phase 4 replication. Fixed endpoints, matched by reset and gait before scoring."""
from statistics import mean
import math
ARMS = {'Rapid': ('R0','R1'), 'Toe': ('T0',), 'Flight': ('F0','F1')}
TRACK = {a:k for k,stages in ARMS.items() for a in stages}
SEEDS = {k:tuple(range(n,n+3)) for k,n in zip(ARMS,(710001,720001,730001))}
PANELS = {k:range(n,n+20) for k,n in zip(ARMS,(1710000,1720000,1730000))}
TOE_DEV = range(1721000,1721020)
STEPS = {a:(4000000 if TRACK[a]=='Rapid' else 8000000) for a in TRACK}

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

def compare(name,a,b):
    assert name in ('Rapid','Flight')
    x,y=validate(a,PANELS[name]),validate(b,PANELS[name])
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
    for k in ('fast_short','persistent_toe','hard_landing'):
        if n and all(v.get(k) is not None and u.get(k) is not None for u,v in pairs):
            measures[k]=[sum(p[i][k] for p in pairs) for i in (0,1)]
            measures[k+'_returns']=[sum(not u[k] and v[k] for u,v in pairs),sum(not u[k] for u,v in pairs)]
    return dict(walks=[a['walking'],b['walking']],strict=[a['strict_walks'],b['strict_walks']],
                hits=hits if n else [None,None],matched=n,matched_starts=[u['start'] for u,v in pairs],
                measures=measures,new_impacts=added,tests=tests,passed=all(tests.values()))


def qualifies_flight(score):
    valid=[r for r in validate(score,PANELS['Flight']) if r['gait']]
    return len(valid)>=16 and mean(x['unloaded'] for x in valid)>=.05-1e-12

def toe_panel(score, starts):
    rows=validate(score,starts,allow_missing=True)
    good=[x for x in rows if x['gait']]
    for x in good:
        assert x['unloaded']<=.10 and x['symptom']==x['persistent_toe']
    missing=sum(x['persistent_toe'] is None for x in good)
    n,h=len(good),score['symptom_n']
    passed=n>=16 and missing==0 and 10*h>=3*n
    assert passed==score['eligible'] and missing==score['unscored']
    return dict(walking=n,events=h,unscored=missing,rate=h/n if n and not missing else None,
                short_steps=score['fast_short_n'],hard_landings=score['hard_landing_n'],eligible=passed)

def outcome(name,a,b=None,source=None):
    if name=='Toe':
        primary=toe_panel(a,PANELS['Toe'])
        dev=toe_panel(a['dev'],TOE_DEV)
        assert not set(x['initial_hash'] for x in a['rows']).intersection(x['initial_hash'] for x in a['dev']['rows'])
        passed=primary['eligible'] and dev['eligible']
        assert passed==a['both_panels']
        q=dict(passed=passed,screen_only=True,endpoint=primary,development=dev,timeline=a['timeline'])
    else:
        q=compare(name,a,b)
        if name=='Rapid':
            q['source_to_repair']=compare(name,source,b)
            q['source_to_control']=compare(name,source,a)
            q['tests']['resolved_vs_source']=q['source_to_repair']['passed']
            q['passed']=all(q['tests'].values())
        else:
            assert qualifies_flight(a)
    q['status']='passed' if q['passed'] else 'missed'
    return q
