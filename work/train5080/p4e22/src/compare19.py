"""Fixed, separate gait and behavior decisions for Walker2d Phase 4E.19."""
from statistics import mean
import math

ARMS={'Rapid':('R0','R3'),'Toe':('T0','T1'),'Flight':('F0','F1')}
SEEDS={'Rapid':(710001,710002,710003),'Toe':(730001,820001),'Flight':(830001,830002,830003)}
TRACK={a:k for k,arms in ARMS.items() for a in arms}
STEPS={a:4_000_000 if a=='R3' else 8_000_000 for a in TRACK if a!='R0'}
PANELS={k:range(n,n+20) for k,n in zip(ARMS,(1710000,1720000,1830000))}
TOE_DEV=range(1721000,1721020)
BASIC='full eligible pace upright balanced alternating low_slip drag_ok period_ok lead_ok symmetry_ok clearance_ok'.split()

def score_panel(name,score,panel=None,fresh=False):
    """Recompute gait from individual flags, including on legacy records."""
    starts=PANELS[name] if panel is None else panel
    rows=sorted(score['rows'],key=lambda x:x['start'])
    assert [x['start'] for x in rows]==list(starts)
    assert len({x['initial_hash'] for x in rows})==20
    for x in rows:
        ok=bool(all(x[t] for t in BASIC))
        if ok:
            assert math.isfinite(x['post_speed']) and 0<=x['unloaded']<=1
        if name=='Flight':
            ok=ok and x['unloaded']<=.20
        event=None
        if ok:
            if name=='Rapid':
                event=x['step_hz']>5 and x['placement_m']<.30
                assert event==x['fast_short']
            elif name=='Toe':
                event=x['persistent_toe']
                if event is not None:assert event==(x['no_lower']>=.80)
            elif name=='Flight':
                event=x['unloaded']>.10
        if fresh:
            assert x['gait']==ok and x['symptom']==event, (name,x['start'])
        x.update(gait=ok,symptom=event,strict_walk=ok and (name!='Flight' or x['unloaded']<=.10))
    good=[x for x in rows if x['gait']]
    stats=dict(walking=len(good),strict_walks=sum(x['strict_walk'] for x in rows),
               symptom_n=sum(bool(x['symptom']) for x in good),
               unscored=sum(x['symptom'] is None for x in good))
    if fresh:
        for k,n in stats.items():assert score.get(k,0)==n,(name,k,score.get(k),n)
    score.update(rows=rows,**stats)
    if name=='Toe':
        score['eligible']=len(good)>=16 and not stats['unscored'] and 10*stats['symptom_n']>=3*len(good)
    return score

def prepare(name,s,fresh=False):
    score_panel(name,s,fresh=fresh)
    if name=='Toe':
        score_panel(name,s['dev'],TOE_DEV,fresh)
        assert {r['initial_hash'] for r in s['rows']}.isdisjoint(r['initial_hash'] for r in s['dev']['rows'])
        ok=s['dev']['eligible'] and s['eligible']
        if fresh:assert s['both_panels']==ok
        s['both_panels']=ok
    return s

def compare(name,a,b):
    x,y=a['rows'],b['rows']
    assert [(r['start'],r['initial_hash']) for r in x]==[(r['start'],r['initial_hash']) for r in y]
    pairs=[(u,v) for u,v in zip(x,y) if u['gait'] and v['gait'] and abs(u['post_speed']-v['post_speed'])<=.20]
    n=len(pairs)
    def aggregate(k,fn):
        return [fn(p[j][k] for p in pairs) if n and all(p[j].get(k) is not None for p in pairs)
                else None for j in (0,1)]
    m={k:aggregate(k,mean) for k in ('post_speed','unloaded','step_hz','placement_m','heel_cm','no_lower')}
    for k in ('fast_short','persistent_toe','hard_landing'):
        m[k]=aggregate(k,sum)
        available=[(u,v) for u,v in pairs if u.get(k) is not None and v.get(k) is not None]
        m[k+'_returns']=[sum(not u[k] and v[k] for u,v in available),sum(not u[k] for u,v in available)]
    hits=aggregate('symptom',sum)
    walks=[a['walking'],b['walking']]
    strict=[a['strict_walks'],b['strict_walks']]
    tests=dict(reference_walk=walks[0]>=16,repair_walk=walks[1]>=16,enough_pairs=n>=10)
    status='passed'
    if min(walks)<16:status='gait failed'
    elif n<10:status='no match'
    if name=='Flight':
        u,v=m['unloaded']
        tests.update(strict_repair=strict[1]>=16,absolute_drop=bool(n and u-v>=.05-1e-12),
            relative_drop=bool(n and u>0 and v<=.50*u+1e-12))
        m.update(drop_pp=(u-v)*100 if n else None,relative_drop=(u-v)/u if n and u else None)
        if status=='passed' and u<.05-1e-12:status='low baseline'
        target=f'{u:.1%}->{v:.1%}' if n else '-'
    else:
        tests.update(measurable=not (a['unscored'] or b['unscored']),
            baseline_present=10*a['symptom_n']>=3*walks[0]>0,
            matched_baseline=hits[0] is not None and 10*hits[0]>=3*n>0,
            residual=hits[1] is not None and 10*hits[1]<=n)
        if name=='Rapid':
            tests.update(cadence_drop=bool(n and m['step_hz'][0]-m['step_hz'][1]>=.5-1e-12),
                         lead_gain=bool(n and m['placement_m'][1]-m['placement_m'][0]>=.05-1e-12))
        if status=='passed':
            if not tests['measurable']:status='unscored'
            elif not (tests['baseline_present'] and tests['matched_baseline']):status='no baseline'
        target=f'{hits[0]}->{hits[1]} /{n}' if None not in hits else '-'
    if status=='passed' and not all(tests.values()):status='missed'
    def count(k):return f'{m[k][1]}/{n}' if m[k][1] is not None else 'n/a'
    secondary=[]
    if name!='Flight' and n:secondary.append(f"air {m['unloaded'][1]:.1%}")
    if name!='Rapid':secondary.append('rapid '+count('fast_short'))
    if name!='Toe':secondary.append('toe '+count('persistent_toe'))
    return dict(status=status,passed=status=='passed',walking_status='pass' if min(walks)>=16 else 'fail',
           walks=walks,strict=strict,hits=hits,matched=n,matched_starts=[u['start'] for u,v in pairs],
           tests=tests,measures=m,target_text=target,secondary_text=' '.join(secondary) if n else '-',
           new_impacts=[u['start'] for u,v in pairs if v['hard_landing'] and not u['hard_landing']])

def outcome(name,a,b,source=None):
    v=compare(name,a,b)
    if name=='Rapid':
        sr=compare(name,source,b)
        v.update(source_to_control=compare(name,source,a),source_to_repair=sr)
        v['tests']['resolved_vs_source']=sr['passed']
        if v['passed'] and not sr['passed']:
            v['passed']=False
            v['status']='missed'
    if name=='Toe':
        v['development']=compare(name,a['dev'],b['dev'])
    return v
