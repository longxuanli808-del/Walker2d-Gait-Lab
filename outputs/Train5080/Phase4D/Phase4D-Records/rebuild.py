"""Reconstruct every 4D comparison from archived diagnostic positions and force traces."""
from pathlib import Path
import sys, csv, io, json, hashlib, math, statistics, os
def load(path): return json.loads(path.read_bytes())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def commit(path,text):
    tmp=path.with_suffix(path.suffix+'.part')
    tmp.write_bytes(text.encode('utf8'))
    os.replace(tmp,path)
def table(path,rows):
    b=io.StringIO(newline='')
    w=csv.DictWriter(b,fieldnames=list(dict.fromkeys(k for x in rows for k in x)))
    w.writeheader();w.writerows(rows)
    commit(path,b.getvalue())
def equal(a,b):
    if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,float):return b is not None and math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-7)
    return a==b
def build(folder,target,phase5):
    root=folder.parents[1];name=folder.name
    source=root/'training'/name
    lock=load(folder/'locked.json')
    for f,checksum in lock['files'].items():
        assert Path(f).name==f and digest(source/f)==checksum,f
    sys.path.insert(0,str(source))
    sys.path.insert(0,str(Path(__file__).resolve().parent/'phase5'))
    import protocol as p, detector, numpy as np, history
    assert lock['plan']==list(map(list,p.plan))
    p.selftest()
    doc=load(folder/'results.json')
    scores=doc['results']
    assert p.verdict(scores)==doc['verdict']
    assert [r['seed'] for r in scores]==[s for i,(_,_,s) in enumerate(p.plan,1) if str(i) not in p.skips(scores)][:len(scores)]
    allrows=[]; checks=[]; pairs=[];resources=[]
    lines=['# Walker2d · Paired gait screening','','**'+name+'** · '+doc['time']+' · '+str(len(scores))+' evaluated, '+str(len(p.skips(scores)))+' validation pairs skipped.','','Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.','','| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |','|---|---|---:|---:|---:|---:|---:|---|']
    reasons=[]; descriptive=[]
    for score in scores:
        seed=score['seed'];case=score['case'];stage=score['stage'];n=score['steps']
        assert n==(2000000 if stage=='pilot' else 10000000)
        idx=p.plan.index((stage,case,seed))+1
        base={'pair':idx,'case':case,'stage':stage,'seed':seed,'training_steps':n}
        arms=[];init=[]
        for a in '01':
            arm='R'+a;g=case+a;k=p.jobkey(g,seed)
            config=load(folder/k/'config.json')
            summary=load(folder/k/'summary.json')
            assert summary['reloaded'] and summary['steps']==n and config['files']==lock['files']
            init.append(summary['initial'])
            checkpoints=load(folder/k/'checkpoints.json')
            for ck in checkpoints:
                for field,suffix in [('model','zip'),('norm','pkl')]:
                    f=root/'checkpoints'/name/k/('step-%d.%s'%(ck['steps'],suffix))
                    assert digest(f)==ck[field],str(f)
            stamp=folder/'diagnostics'/f's{seed}-{g}-{n//1000000}M'
            meta=load(stamp.with_suffix('.json'))
            assert meta['checkpoint']==checkpoints[-1] and checkpoints[-1]['steps']==n
            data=stamp.with_suffix('.npz')
            assert digest(data)==meta['sha256']
            r=detector.score(meta,data)
            old=load(stamp.with_suffix('.scores.json'))['episodes']
            assert len(old)==len(r)==20
            with np.load(data,allow_pickle=False) as tr:
                for j,x in enumerate(r):
                    num=str(x['start'])
                    p.inspect_walk(x,tr['p'+num],tr['f'+num],case)
                    assert equal(x,old[j]),(k,num,[u for u in x if not equal(x[u],old[j].get(u))])
                    bad=[t for t in p.CHECKS[:-1] if not x[t]] if x['full'] else ['incomplete']
                    allrows.append(dict(**base,arm=arm,matched=x['start'] in score['starts'],missed=' | '.join(bad),**x))
            arms.append(r)
            strict=sum(x['gait'] and x['unloaded']<=.10 for x in r)
            good=[x for x in r if x['gait']]
            rates=[str(sum(t[k] for t in good))+'/'+str(len(good)) if good else '—' for k in ('fast_short','hard_landing','excess_flight')]
            descriptive.append(f"| {idx} | {arm} | {len(good)}/20 | "+' | '.join(rates)+' |')
            cnt={t:sum(bool(x[t]) for x in r) for t in p.CHECKS}
            missed=sorted([(v,t) for t,v in cnt.items() if t!='gait' and v<20])
            msg=', '.join(f'{t} {v}/20' for v,t in missed) or 'none'
            reasons.append(f"| {idx} | {arm} | {strict}/20 | {msg} |")
            checks.append(dict(**base,arm=arm,**cnt,strict_flight_walk=strict))
            logs=[json.loads(line) for line in (folder/k/'metrics.jsonl').read_bytes().splitlines()]
            assert logs[-1]['steps']==n
            resources.append(dict(**base,arm=arm,device=config['device'],elapsed_s=summary['elapsed'],
                iterations=logs[-1]['iterations'],min_available_gib=min(l['availableGiB'] for l in logs),
                peak_rss_gib=max(l['rssGiB'] for l in logs)))
        assert init[0]==init[1]
        fresh=p.assess(stage,case,seed,*arms)
        assert equal(fresh,{k:score[k] for k in fresh})
        den=score['matched']
        flags=', '.join(k for k,v in score['gates'].items() if not v)
        counts=[f"{score[t+'_hits']}/{den}" if den else '—' for t in ['R0','R1']]
        walks=[score[t]['walking'] for t in ['R0','R1']]
        missed=[t for t in ('R0','R1') if not score['gates'][t+'_walk']]
        if missed:
            result='Below 16 walks in '+' and '.join(missed)
        elif not score['gates']['matched']:
            result='Fewer than 10 matches'
        elif not score['gates']['observed']:
            result='Baseline event rate below 30%'
        elif not score['gates']['resolved']:
            result='Repair event rate above 10%'
        else:result='Pass'
        lines.append(f"| {case} | {stage} | {seed} | {walks[0]}/20 | {walks[1]}/20 | {counts[0]} | {counts[1]} | {result} |")
        pairs.append(dict(**base,walks_R0=walks[0],walks_R1=walks[1],matched=den,
            R0_events=score['R0_hits'] if den else None,R1_events=score['R1_hits'] if den else None,
            passed=score['passed'],missed=flags))
    lines+=['','## Walking checks','','The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. The flight recheck alone allows up to 20% for the paired comparison.','','| Pair | Arm | Strict walks | Individual checks |','|---|---|---:|---|']+reasons
    lines+=['','## Events within each arm','','These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. The cadence and impact studies exclude excess flight by design.','','| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |','|---|---|---:|---:|---:|---:|']+descriptive
    lines+=['','## Candidate decisions','']+[f"- {c.capitalize()} · {v}" for c,v in doc['verdict'].items()]
    lines+=['','A failed pilot stops that candidate. A pass still requires both preselected validation seeds. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.','','[Checks](Phase4D-Checks.csv) · [Trials](Phase4D-Episodes.csv) · [Computer use](Phase4D-Compute.csv) · [Rules](Protocol.json)']
    target.mkdir(parents=True,exist_ok=True)
    table(target/'Phase4D-Pairs.csv',pairs);table(target/'Phase4D-Episodes.csv',allrows)
    table(target/'Phase4D-Checks.csv',checks);table(target/'Phase4D-Compute.csv',resources)
    commit(target/'Phase4D-Report.md','\n'.join(lines)+'\n')
    commit(target/'Protocol.json',(source/'study.json').read_text(encoding='utf8'))
    info=history.build(folder/'results.json',phase5)
    print('Verified',len(scores),'pairs,',len(allrows),'trials.',doc['verdict'],flush=True)
    return info
if __name__=='__main__':
    build(*[Path(v).resolve() for v in sys.argv[1:]])
