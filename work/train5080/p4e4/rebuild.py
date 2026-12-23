"""Reconstruct every 4E comparison from archived diagnostic positions and force traces."""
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
def build(folder,target):
    root=folder.parents[1];name=folder.name
    source=root/'training'/name
    lock=load(folder/'locked.json')
    for f,checksum in lock['files'].items():
        assert Path(f).name==f and digest(source/f)==checksum,f
    sys.path.insert(0,str(source))

    import protocol as p, detector, numpy as np
    assert lock['plan']==list(map(list,p.plan))
    p.selftest()
    doc=load(folder/'results.json')
    scores=doc['results']
    assert p.verdict(scores)==doc['verdict']
    assert [r['seed'] for r in scores]==[s for i,(_,_,s) in enumerate(p.plan,1) if str(i) not in p.skips(scores)][:len(scores)]
    allrows=[]; checks=[]; pairs=[];resources=[]
    lines=['# Walker2d · Rapid short steps','','**'+name+'** · '+doc['time']+' · '+str(len(scores))+' evaluated, '+str(len(p.skips(scores)))+' planned slots skipped.','','Each row compares two new fits with matched initial weights. Counts use 20 starts per arm. A match requires both arms to walk at speeds within 0.20 m/s. A dash means there is no valid event denominator. No recurrence test has run.','','| Case | Stage | Seed | R0 walks | R1 walks | R0 events | R1 events | Decision |','|---|---|---:|---:|---:|---:|---:|---|']
    lines[2:2]=['Both arms keep the shared bilateral policy and now use PPO early stopping within each rollout. R0 keeps the previous reward. R1 adds a cost for low support. The walking and repair checks are unchanged. This tests the reward contrast within each pair. Comparisons to earlier seeds cannot isolate the individual effects of the training and reward changes.','']
    reasons=[]; descriptive=[]
    matched_rows=[]
    detail=['','## Comparison by start','','A trial must pass the entire walking screen before contributing a target label. Cadence must exceed 5 steps/s and median forward lead at landing must be under 30 cm on the same trial. Decisions use unrounded values. The figures below are arithmetic means over matched starts. A missing value means no match.','',
        '| Seed | Arm | Matched | Speed (m/s) | Steps/s | Forward lead (cm) | Weaker foot (%) | Unsupported (%) | New hard landings |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for score in scores:
        seed=score['seed'];case=score['case'];stage=score['stage'];n=score['steps']
        assert n==p.budget(stage)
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
            assert config['target_kl']==.015 and config['lr']==.0003 and config['epochs']==10
            assert len(logs)==313*(n//2000000)+1
            assert all(a['adam_steps']+b['used_minibatches']==b['adam_steps'] for a,b in zip(logs,logs[1:]))
            assert all((0<x['used_minibatches']<=x['planned_minibatches'])and (x['short_update']==(x['used_minibatches']<x['planned_minibatches'])) for x in logs[1:])
            assert logs[-1]['adam_steps']==summary['adam_steps']
            assert sum(t['planned_minibatches'] for t in logs)==(312*250+130)*(n//2000000)
            assert len({trial['initial_hash'] for trial in r})==20
            resources.append(dict(**base,arm=arm,device=config['device'],elapsed_s=summary['elapsed'],
                planned_minibatches=sum(t['planned_minibatches'] for t in logs),used_minibatches=summary['adam_steps'],
                short_updates=sum(t['short_update'] for t in logs),median_logged_kl=statistics.median(t['kl'] for t in logs[1:]),

                iterations=logs[-1]['iterations'],min_available_gib=min(l['availableGiB'] for l in logs),
                peak_rss_gib=max(l['rssGiB'] for l in logs)))
        assert init[0]==init[1]
        fresh=p.assess(stage,case,seed,*arms)
        assert equal(fresh,{k:score[k] for k in fresh})
        den=score['matched']
        matched=[[x for x in arm if x['start'] in score['starts']] for arm in arms]
        assert all(len(k)==den for k in matched)
        new_hard=sum(y['hard_landing'] and not x['hard_landing'] for x,y in zip(*matched))
        for i,seq in enumerate(matched):
            def avg(field,factor=1):
                return statistics.mean(t[field] for t in seq)*factor if seq else None
            fields=dict(speed_m_s=avg('post_speed'),cadence_Hz=avg('step_hz'),
                placement_cm=avg('placement_m',100),weaker_foot_pct=avg('minor',100),unsupported_pct=avg('unloaded',100))
            role='R'+str(i)
            hits=new_hard if i==1 and den else None
            matched_rows.append(dict(**base,arm=role,matched=den,**fields,new_hard=hits))
            vals=['—' if v is None else f'{v:.3f}' for v in fields.values()]
            detail.append('| '+' | '.join([str(seed),role,str(den),*vals,str(hits) if hits is not None else '—'])+' |')
        if den:
            assert abs((matched_rows[-1]['cadence_Hz']-matched_rows[-2]['cadence_Hz'])-score['changes']['rate'])<1e-8
            assert abs((matched_rows[-1]['placement_cm']-matched_rows[-2]['placement_cm'])-100*score['changes']['placement'])<1e-8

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
        elif not score['gates']['lower_rate']:result='Cadence improvement below 0.5 steps/s'
        elif not score['gates']['longer_placement']:result='Placement gain under 5 cm'
        elif not score['gates']['no_new_impacts']:result='New hard landing'
        else:result='Pass'
        assert score['passed']==all(score['gates'].values())
        lines.append(f"| {case} | {stage} | {seed} | {walks[0]}/20 | {walks[1]}/20 | {counts[0]} | {counts[1]} | {result} |")
        pairs.append(dict(**base,walks_R0=walks[0],walks_R1=walks[1],matched=den,
            R0_events=score['R0_hits'] if den else None,R1_events=score['R1_hits'] if den else None,
            passed=score['passed'],missed=flags,**score['changes']))
    lines+=['','## Walking checks','','The last column lists checks with at least one failure. Counts are passes. The strict column applies a 10% unsupported-time ceiling to all cases. Both models use the same 11 checks.','','| Pair | Arm | Strict walks | Individual checks |','|---|---|---:|---|']+reasons
    lines+=['','## Events within each arm','','These counts describe trials passing the walking checks in each arm separately. They can reveal a different behavior, but only a matched comparison on the preselected target can establish a repair. A dash indicates no qualifying trials. No trial above the flight ceiling qualifies for cadence scoring.','','| Pair | Arm | Walks | Fast short steps | Hard landing | Excess flight |','|---|---|---:|---:|---:|---:|']+descriptive
    lines+=detail+['','[Matched metrics](Phase4E4-Matched.csv)']
    lines+=['','## PPO optimization','','Each 2M fit collects 313 rollouts. For each rollout the optimizer stops early when its minibatch estimate of KL exceeds 0.0225. An abbreviated update uses fewer minibatches than planned. All counts use actual Adam steps. Environment step budgets stay fixed.','','| Training seed | Arm | Rollouts | Abbreviated updates | Adam steps | Maximum steps | Median logged KL |','|---|---|---:|---:|---:|---:|---:|']
    for res in resources:
        lines.append("| {seed} | {arm} | {iterations} | {short_updates} | {used_minibatches} | {planned_minibatches} | {median_logged_kl:.5f} |".format(**res))
    lines+=['','## Candidate decisions','']+[f"- {c.capitalize()} · {v}" for c,v in doc['verdict'].items()]
    lines+=['','The pilot and replication each run for 2M steps per arm. Both must pass independently to begin the 10M validations. Both validation seeds must also pass. Event rates require at least 10 matched starts for a decision. They cannot substitute for walking. Passing numerical checks still requires motion review before the next experiment.','','[Checks](Phase4E4-Checks.csv) · [Trials](Phase4E4-Episodes.csv) · [Computer use](Phase4E4-Compute.csv) · [Rules](Protocol.json)']
    target.mkdir(parents=True,exist_ok=True)
    table(target/'Phase4E4-Matched.csv',matched_rows)
    table(target/'Phase4E4-Pairs.csv',pairs);table(target/'Phase4E4-Episodes.csv',allrows)
    table(target/'Phase4E4-Checks.csv',checks);table(target/'Phase4E4-Compute.csv',resources)
    commit(target/'Phase4E4-Report.md','\n'.join(lines)+'\n')
    commit(target/'Protocol.json',(source/'study.json').read_text(encoding='utf8'))
    info=dict(run=name,study=doc['verdict'],source_lock_sha256=digest(folder/'locked.json'),
        results_sha256=digest(folder/'results.json'),eligible_for_motion_review=doc['verdict']['cadence']=='MOTION REVIEW REQUIRED',
        skipped=p.skips(scores),promotion=False,other_cases=False)
    commit(target/'Screen.json',json.dumps(info,indent=2)+'\n')
    print('Verified',len(scores),'pairs,',len(allrows),'trials.',doc['verdict'],flush=True)
    return info
if __name__=='__main__':
    build(*[Path(v).resolve() for v in sys.argv[1:]])
