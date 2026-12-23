"""Rebuild trial and paired estimates. Python 3.10+ standard library, local data only."""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean
from hashlib import sha256
import json, csv, math
BASE = Path(__file__).resolve().parent
DATA = BASE/'data'
CASES = {'Rapid':['cadence_hz','placement_cm'], 'Toe':['loaded_heel_cm','high_heel_pct','missed_lowering_pct'], 'Flight':['unsupported_pct','longest_ms']}
ARMS = 'UCHF'
ENDPOINTS = ('trials','valid','falls','other_invalid','target_events','joint')
def read(name):
    with (DATA/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))
def require(ok, detail):
    if not ok: raise ValueError(detail)
def check_trial(t):
    case=t['case']
    require(t['gait'] in ('True','False') and t['full'] in ('True','False'), 'completion flag')
    valid=t['gait']=='True'
    if not valid:
        require(t['failure'] and t['target_event']=='' and t['joint']=='False','invalid trial scored')
        require((t['failure']=='fall')==(t['full']=='False'),'fall code')
        return
    require(t['full']=='True' and not t['failure'], 'valid trial incomplete')
    v={k:float(t[k]) for k in CASES[case]+['speed_mae_m_s','speed_gap_m_s']}
    require(all(map(math.isfinite,v.values())),'non-finite')
    if case=='Rapid': target=v['cadence_hz']>5 and v['placement_cm']<30
    if case=='Toe': target=v['missed_lowering_pct']>=80
    if case=='Flight': target=v['unsupported_pct']>10
    joint=not target and v['speed_mae_m_s']<=.15 and v['speed_gap_m_s']>=.15
    require((t['target_event'],t['joint'])==(str(target),str(joint)), 'trial classification changed')
def summarize(rows):
    walks=[r for r in rows if r['gait']=='True']
    n=len(walks)
    events=sum(r['target_event']=='True' for r in walks)
    falls=sum(r['failure']=='fall' for r in rows)
    joint=sum(r['joint']=='True' for r in rows)
    decision='unassessable' if n<16 else ('maintained' if events/n<=.1 else 'recurrent' if events/n>=.3 else 'ambiguous')
    return dict(trials=len(rows),valid=n,falls=falls,other_invalid=len(rows)-n-falls,
                target_events=events,joint=joint,decision=decision,passed=bool(joint>=16 and decision=='maintained'),
                order_joint={o:sum(r['joint']=='True' and r['order']==o for r in rows) for o in ('slow-first','fast-first')},
                valid_means={k:mean(float(r[k]) for r in walks) if walks else None for k in ('speed_mae_m_s','speed_gap_m_s')},
                failure_reasons=dict(Counter(r['failure'] for r in rows if r['failure'])))
def contrast(a,b,metrics):
    require(a.keys()==b.keys(),'mismatched initial states')
    pairs=[(a[k],b[k]) for k in sorted(a)]
    valid=[(x,y) for x,y in pairs if x['gait']==y['gait']=='True']
    changes={}
    for metric in metrics:
        delta=[float(x[metric])-float(y[metric]) for x,y in valid]
        changes[metric]={'mean_delta':mean(delta) if delta else None, 'higher':sum(v>0 for v in delta),
                         'lower':sum(v<0 for v in delta),'ties':delta.count(0)}
    table=Counter((x['joint']=='True',y['joint']=='True') for x,y in pairs)
    return dict(both=table[True,True],gain=table[True,False],loss=table[False,True],neither=table[False,False],
                paired_valid=len(valid),differences=changes)
def main():
    rows=read('Trials.csv')
    groups=defaultdict(dict)
    for r in rows:
        check_trial(r)
        k=r['case']+'-'+r['arm']
        pair=(r['start'],r['order'],r['initial_hash'])
        require(pair not in groups[k],'duplicate start')
        groups[k][pair]=r
    expected=[c+'-'+a for c in CASES for a in ARMS]
    require(set(expected)==set(groups),'unexpected arms')
    sources=read('Sources.csv')
    src={r['case']+'-'+r['arm']:r for r in sources}
    require(len(sources)==len(expected) and src.keys()==groups.keys(),'source mismatch')
    arms={}
    identity=defaultdict(list)
    for k in expected:
        g=groups[k]
        require(len(g)==len({v[0] for v in g})==len({v[2] for v in g})==20,'nonunique or missing starts')
        require(Counter(v[1] for v in g)=={'slow-first':10,'fast-first':10},'order counts')
        arms[k]=summarize(list(g.values()))
        score=(DATA/'scores'/(k+'.json')).read_bytes()
        require(sha256(score).hexdigest()==src[k]['score_sha256'],'source SHA-256')
        rec=json.loads(score)
        valid=[r for r in rec['rows'] if r['gait']]
        require(len(valid)==arms[k]['valid'] and rec['trace_sha256']==src[k]['trajectory_sha256'],'score mismatch')
        arms[k]['flags_on_valid']={f:sum(r[f] is True for r in valid) for f in ['fast_short','persistent_toe','excess_flight','hard_landing']}
        identity[(src[k]['policy_sha256'],src[k]['trajectory_sha256'])].append(k)
    pairs={}
    for c,metrics in CASES.items():
        for a,b in ['FC','FH','CU','FU','HC','HU']:
            pairs[c+'-'+a+'-'+b]=contrast(groups[c+'-'+a],groups[c+'-'+b],metrics)
    summary={m:sum(a[m] for a in arms.values()) for m in ENDPOINTS}
    report=dict(**summary,arms=arms,pairs=pairs,identical_policy_and_trace=list(identity.values()))
    (BASE/'results.json').write_text(json.dumps(report,allow_nan=False,indent=2)+'\n',encoding='utf-8')
    print(summary)
    for k,r in arms.items():
        print(k, *(r[m] for m in ENDPOINTS[1:]),*r['order_joint'].values(), *(round(x,4) for x in r['valid_means'].values()),r['flags_on_valid'])
    print('Matching archived policy and trace hashes',list(identity.values()))
    for k,r in pairs.items():
        if k.endswith('F-C'): print(k,r)
if __name__=='__main__': main()
