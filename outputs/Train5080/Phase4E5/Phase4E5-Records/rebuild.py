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
    import stride
    target.mkdir(exist_ok=True,parents=True)
    spec=load(source/'study.json')
    report=['# Walker2d · Baseline reliability under two PPO stopping rules','',
        f"**Phase 4E.5** · {len(scores)} of 2 pairs evaluated · {doc['time']}",'',
        'Each row represents a CPU fit from scratch using the frozen 4E.4 baseline reward. A disables early stopping and B sets target KL to 0.015. Each pair shares the training seed, starting weights and 20 evaluation starts. The two pairs reuse the original 4E.4 baseline seeds and evaluation sets. The comparison is exploratory.','',
        '## Primary endpoints','',
        'The screen requires at least 16 walking passes in 20 trials and rapid short steps in at least 30% of walking passes on each seed separately. A valid event requires over 5 verified steps/s and median lead below 30 cm. A dash means the model had no qualifying walks. Walking with a fault per 20 starts is a joint count. No repair or recurrence is tested.','',
        '| Seed | KL stop | Complete | Walks | Walks with fault / all | Fault / walks | Screen | Median duration (s) |',
        '|---|---|---:|---:|---:|---:|---|---:|']
    work=['','## Optimization and provenance','',
        'All fits use 128 environments and 313 iterations. A full budget permits 78,130 optimizer steps per fit. Stopping early affects only the remainder of the current optimization pass. The first shortened update column gives the environment step count. The historical comparison checks deterministic evaluation arrays against the archived 4E.4 R0 policy on the same 20 starts.','',
        '| Seed | KL stop | Adam steps | Short updates | First shortened update | Peak sampled RAM for job (GiB) | Historical trace equality |',
        '|---|---|---:|---:|---:|---:|---|']
    motion=['','## Foot separation','',
        'Maximum absolute horizontal distance between foot centers, computed for each trajectory including initial and terminal poses. The table shows median maxima within each outcome. Short episodes have less time to develop separation. This descriptive check cannot change eligibility.','',
        '| Seed | KL stop | Early endings | Median max (cm) | Full episodes | Median max (cm) |',
        '|---|---|---:|---:|---:|---:|']
    for idx,score in enumerate(scores,1):
        seed=score['seed']
        stage,case,_=p.plan[idx-1]
        n=p.budget(stage)
        assert n==score['steps']==2000000 and case==score['case'] and stage==score['stage']
        base=dict(pair=idx,stage=stage,seed=seed,training_steps=n)
        ref=spec['provenance'][str(seed)]
        sets=[];runs=[];configs=[];info=[]
        for i,arm in enumerate(('off','on')):
            group=case+str(i)
            key=p.jobkey(group,seed)
            loc=folder/key
            cfg=load(loc/'config.json')
            summary=load(loc/'summary.json')
            state=load(loc/'state.json')
            cfg_stop=p.setting(group)[1]
            assert cfg['target_kl']==cfg_stop and cfg['reward_arm']=='cadence0'
            assert cfg['lr']==.0003 and cfg['epochs']==10 and cfg['batch_size']==256
            assert cfg['envs']==128 and cfg['device']=='cpu' and cfg['seed']==seed
            assert cfg['group']==summary['group']==state['group']==group
            assert cfg['files']==lock['files'] and cfg['lock']==digest(root/'requirements-lock.txt')
            assert summary['initial']==ref['initial'] and summary['reloaded'] and summary['metrics']['action_check']
            assert state['status']=='done' and cfg['steps']==summary['steps']==state['steps']==n
            configs.append({k:v for k,v in cfg.items() if k not in ['group','start','target_kl']})
            checkpoints=load(loc/'checkpoints.json')
            assert [x['steps'] for x in checkpoints]==cfg['save']
            for ck in checkpoints:
                for field,ext in [('model','zip'),('norm','pkl')]:
                    f=root/'checkpoints'/name/key/('step-%d.%s'%(ck['steps'],ext))
                    assert digest(f)==ck[field],str(f)
            offset=folder/'diagnostics'/f's{seed}-{group}-2M'
            meta=load(offset.with_suffix('.json'))
            assert meta['train_seed']==seed and meta['group']==group
            assert meta['checkpoint']==checkpoints[-1] and meta['steps']==n
            data=offset.with_suffix('.npz')
            assert digest(data)==meta['sha256']
            rows=detector.score(meta,data)
            old=load(offset.with_suffix('.scores.json'))['episodes']
            assert len(old)==len(rows)==20
            historic=root/'references'/f's{seed}-cadence0-2M.npz'
            assert digest(historic)==ref['archive_trace_sha256']
            by_completion={True:[],False:[]}
            with np.load(data,allow_pickle=False) as tr,np.load(historic,allow_pickle=False) as refz:
                reproduced=set(tr.files)==set(refz.files) and all(np.array_equal(tr[x],refz[x]) for x in tr.files)
                for j,r in enumerate(rows):
                    a=str(r['start']);q=tr['p'+a];z=tr['f'+a]
                    p.inspect_walk(r,q,z,case)
                    assert equal(r,old[j]),(key,a)
                    assert len(q)==r['steps']+1 and len(z)==r['steps']*4
                    x,_=stride._kinematics(q.astype('f8'))
                    sep=float(np.abs(x[:,0]-x[:,1]).max())*100
                    by_completion[r['full']].append(sep)
                    missed=[k for k in p.CHECKS[:-1] if not r[k]] if r['full'] else ['incomplete']
                    allrows.append(dict(**base,arm=arm,matched=r['start'] in score['starts'],missed=' | '.join(missed),
                        max_separation_cm=sep,end_z_m=float(q[-1,1]),end_angle_rad=float(q[-1,2]),**r))
            sets.append(rows)
            s=score[arm]
            checks.append(dict(**base,arm=arm,**s['checks']))
            walks=s['walking'];hits=s['symptom_n']
            hits_str=f'{hits}/{walks}' if walks else '—'
            median=statistics.median(r['seconds'] for r in rows)
            status='met' if s['eligible_baseline'] else 'missed'
            report.append(f"| {seed} | {arm} | {s['full']}/20 | {walks}/20 | {hits}/20 | {hits_str} | {status} | {median:.3f} |")
            def spread(flag):
                vals=by_completion[flag]
                return f'{len(vals)} | '+(f'{statistics.median(vals):.2f}' if vals else '—')
            motion.append(f'| {seed} | {arm} | {spread(False)} | {spread(True)} |')
            logs=[json.loads(line) for line in (loc/'metrics.jsonl').read_bytes().splitlines()]
            runs.append(logs)
            assert len(logs)==314 and logs[-1]['steps']==n and logs[-1]['adam_steps']==summary['adam_steps']
            assert [x['steps'] for x in logs]==[6400*i for i in range(313)]+[n]
            assert logs[1]['rollout_hash']==summary['first_rollout']
            assert all(a['adam_steps']+b['used_minibatches']==b['adam_steps'] for a,b in zip(logs,logs[1:]))
            assert all(0<x['used_minibatches']<=x['planned_minibatches'] and x['short_update']==(x['used_minibatches']<x['planned_minibatches']) for x in logs[1:])
            assert sum(x['planned_minibatches'] for x in logs)==78130
            short=[x['steps'] for x in logs if x['short_update']]
            if not i:assert not short and summary['adam_steps']==78130
            first=short[0] if short else None
            rec=dict(**base,arm=arm,device=cfg['device'],elapsed_s=summary['elapsed'],planned_minibatches=78130,
                 used_minibatches=summary['adam_steps'],short_updates=len(short),first_shortened=first,
                 iterations=logs[-1]['iterations'],median_logged_kl=statistics.median(x['kl'] for x in logs[1:]),
                 min_available_gib=min(x['availableGiB'] for x in logs),peak_rss_gib=max(x['rssGiB'] for x in logs),
                 historical_arrays_equal=reproduced if i else None,historical_adam_steps=ref['updates'] if i else None)
            resources.append(rec)
            history=('identical' if reproduced else 'different') if i else '—'
            work.append(f"| {seed} | {arm} | {summary['adam_steps']:,} | {len(short)} | {first or '—'} | {rec['peak_rss_gib']:.2f} | {history} |")
        assert configs[0]==configs[1]
        same=0
        for left,right in zip(runs[0][1:11],runs[1][1:11]):
            assert left['rollout_hash']==right['rollout_hash']
            same+=1
            if right['short_update']:break
        fresh=p.assess(stage,case,seed,*sets)
        assert equal(fresh,{k:score[k] for k in fresh}) and fresh['starts']==score['starts']
        pairs.append(dict(**base,full_off=score['off']['full'],full_on=score['on']['full'],
                  walks_off=score['off']['walking'],walks_on=score['on']['walking'],
                  events_off=score['off']['symptom_n'],events_on=score['on']['symptom_n'],matched=score['matched'],
                  walks_off_only=sum(a['gait'] and not b['gait'] for a,b in zip(*sets)),
                  walks_on_only=sum(b['gait'] and not a['gait'] for a,b in zip(*sets)),
                  equal_initial_rollouts_checked=same))
    report.extend(['','The two policies for each seed had equal initial parameter hashes and equal recorded rollout hashes through the first abbreviated update (up to ten recorded rollouts). Shared walking passes within 0.20 m/s are provided separately for context.','',
        ' · '.join('KL '+key+' **'+desc+'**' for key,desc in doc['verdict'].items()),*motion,*work,'',
        'Training seeds are the independent units. Evaluation starts on the same fit are repeated measures. The original paired repair requirements still apply in any future repair study.','',
        '[Design](Protocol.json) · [Starts](Phase4E5-Episodes.csv) · [Pairs](Phase4E5-Pairs.csv) · [Walking checks](Phase4E5-Checks.csv) · [Optimization](Phase4E5-Compute.csv)',''])
    for label,rows in [('Episodes',allrows),('Checks',checks),('Pairs',pairs),('Compute',resources)]:
        table(target/f'Phase4E5-{label}.csv',rows)
    commit(target/'Phase4E5-Report.md','\n'.join(report))
    commit(target/'Protocol.json',(source/'study.json').read_text(encoding='utf8'))
    print('Verified scores and weights for',len(scores),'pairs.',doc['verdict'])
if __name__=='__main__':build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
