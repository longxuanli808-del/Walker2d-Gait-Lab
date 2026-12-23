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
    import stride
    target.mkdir(exist_ok=True,parents=True)
    spec=load(source/'study.json')
    q=load(folder/'queue.json')
    doc=load(folder/'results.json')
    assert q['status']=='done' and q['completed']==len(p.plan)
    assert lock['plan']==list(map(list,p.plan))
    assert doc['verdict']==p.verdict(doc['results'])
    assert len(doc['results'])==3
    summary=['# Walker2d | Three exploratory pilots','',
        'Each R0 is evaluated on 20 new starts. A case proceeds to R1 only at 16 or more walking trials and a target rate of at least 30% among those walks. R1 training starts from scratch with the same seed, starting weights and 2M environment steps. Each fit uses CPU PPO, 128 environments and no KL stopping. A dash indicates that an event rate or paired comparison is undefined.','',
        '| Case | Seed | Arm | Source | Full | Walks | Strict | Target / walks | Median time (s) |',
        '|---|---:|---|---|---:|---:|---:|---:|---:|']
    compare=['','## Matched comparison','',
        'Both policies must walk from the same initial state at speeds within 0.20 m/s. The pilot requires at least 10 matches, a baseline event rate of at least 30% and a repaired rate of at most 10%. Each arm needs at least 16 walking passes. R1 must also reach 16 strict walking passes. A failed walk has no event label. Unassessable effects provide no evidence of repair.','',
        '| Case | Matched | R0 target | R1 target | Result |','|---|---:|---:|---:|---|']
    observations=['','## Measurements on walking trials','',
        'Each value is the mean of the indicated measure across walking trials for that arm. Leads describe median separation at accepted touchdowns. Load is the lower empirical 90th percentile of per-strike peaks in body weights (BW). The two arms can have different sets of walking trials. Use the matched rows for effects.','',
        '| Case | Arm | Speed (m/s) | Cadence (Hz) | Lead (cm) | Load (BW) | Unsupported |',
        '|---|---|---:|---:|---:|---:|---:|']
    episodes=[];pairs=[];checks=[];compute=[];masters=[]
    def fmt(v):return '—' if v is None else f'{v:.3f}'
    for entry,score in zip(p.plan,doc['results']):
        stage,c,seed=entry
        assert (score['stage'],score['case'],score['seed'])==entry
        label={'flight':'Excess flight','cadence':'Rapid short steps','impact':'Landing impact'}[c]
        assert (score['R1'] is not None)==score['R0']['eligible_baseline']
        arms=[];cfgs=[];inits=[]
        for i in range(1+int(score['R1'] is not None)):
            g=c+str(i);arm='R'+str(i)
            base=dict(case=c,arm=arm,seed=seed)
            k=p.jobkey(g,seed);d=folder/k
            cfg=load(d/'config.json');s=load(d/'summary.json')
            st=load(d/'state.json')
            assert st['status']=='done' and st['steps']==cfg['steps']==s['steps']==2000000
            assert cfg['seed']==seed and cfg['lr']==.0003 and cfg.get('target_kl') is None
            assert s['reloaded'] and cfg['envs']==128 and cfg['batch_size']==256 and cfg['epochs']==10
            assert cfg['lock']==digest(root/'requirements-lock.txt')
            ch=load(d/'checkpoints.json')
            assert [v['steps'] for v in ch]==cfg['save'] and ch[-1]['steps']==2000000
            for h in ch:
                for typ,ext in [('model','zip'),('norm','pkl')]:
                    assert digest(root/'checkpoints'/name/k/f"step-{h['steps']}.{ext}")==h[typ]
            reused=i==0 and c in spec['origins']
            if reused:
                o=spec['origins'][c]
                assert s['initial']==o['initial'] and ch[-1]==o['checkpoint']
                assert digest(d/'config.json')==o['config_sha']==digest(root/'results'/o['source']/o['key']/'config.json')
                for f in ('gait_reward.py','train.py','sample.py','protocol.py'):
                    assert digest(root/'training'/o['source']/f)==cfg['files'][f]
                assert cfg['files']['gait_reward.py']==o['reward_sha']
            else:
                assert cfg['files']==lock['files'] and cfg['reward_arm']==g and s['adam_steps']==78130
            cfgs.append({k:cfg[k] for k in ['task','seed','workers','envs','batch_size','rollout','epochs','lr','policy','feature_stats','mlp','gamma','gae_lambda','device','versions','lock']})
            inits.append(s['initial'])
            logs=[json.loads(l) for l in (d/'metrics.jsonl').read_bytes().splitlines()]
            assert logs[-1]['steps']==2000000 and len(logs)==314
            compute.append(dict(**base,reused=reused,run=cfg['run'],initial=s['initial'],steps=s['steps'],iterations=logs[-1]['iterations'],
                adam_steps=s.get('adam_steps'),elapsed_s=s['elapsed'],min_available_gib=min(l['availableGiB'] for l in logs)))
            f=folder/'diagnostics'/f's{seed}-{g}-2M'
            rec=load(f.with_suffix('.json'));data=f.with_suffix('.npz')
            assert digest(data)==rec['sha256'] and rec['checkpoint']==ch[-1]
            assert rec['train_seed']==seed and rec['group']==g and rec['starts']==list(p.starts(*entry))
            raw=detector.score(rec,data);stored=load(f.with_suffix('.scores.json'))['episodes']
            assert len(stored)==len(raw)==20
            with np.load(data,allow_pickle=False) as tr:
                for j,r in enumerate(raw):
                    a=str(r['start']);pos=tr['p'+a];z=tr['f'+a]
                    p.inspect_walk(r,pos,z,c)
                    assert equal(r,stored[j]),(g,a)
                    x,_=stride._kinematics(pos.astype('f8'))
                    missed=[t for t in p.CHECKS[:-1] if not r[t]] if r['full'] else ['incomplete']
                    episodes.append(dict(**base,matched=r['start'] in score['starts'],strict_walk=bool(r['gait'] and r['unloaded']<=.10),
                        missed=' | '.join(missed),max_sep_cm=float(np.max(np.abs(x[:,0]-x[:,1])))*100,
                        end_height=float(pos[-1,1]),**r))
            arms.append(raw)
            z=score[arm]
            checks.append(dict(**base,**z['checks'],strict_walks=z['strict_walks']))
            div=z['walking']
            hits=str(z['symptom_n'])+'/'+str(div) if div else '—'
            src=cfg['run'] if reused else 'New fit'
            summary.append(f"| {label} | {seed} | {arm} | {src} | {z['full']}/20 | {div}/20 | {z['strict_walks']}/20 | {hits} | {statistics.median(r['seconds'] for r in raw):.3f} |")
            vals=[fmt(z[k]*m if z[k] is not None else None) for k,m in [('speed',1),('step_hz',1),('placement_m',100),('landing_bw',1),('unloaded',100)]]
            if vals[-1]!='—':vals[-1]+='%'
            observations.append('| '+' | '.join([label,arm,*vals])+' |')
        assert all(x==cfgs[0] for x in cfgs) and len(set(inits))==1
        assert equal(p.assess(*entry,*arms),score)
        n=score['matched']
        counts=[(str(score[k])+'/'+str(n)) if n else '—' for k in ('R0_hits','R1_hits')]
        compare.append('| '+' | '.join([label,str(n) if n is not None else '—',*counts,doc['verdict'][c]])+' |')
        pairs.append(dict(case=c,seed=seed,baseline_pass=score['R0']['eligible_baseline'],matched=n,
             target_before=score['R0_hits'],target_after=score['R1_hits'],pilot_pass=score['passed'],verdict=doc['verdict'][c],
             **{'delta_'+k:v for k,v in score['changes'].items()},**{'gate_'+k:v for k,v in score['gates'].items()}))
    summary+=['','The flight screen follows Phase 4D. Walking tests in this case allow up to 20% unsupported time so that the target above 10% can be observed. Strict walks use the 10% ceiling for every case. The other ten checks apply in both versions.','',
        'The two frozen baselines were selected after examining earlier trials. All primary resets here are new. The cadence R1 reward and the flight R0 reward share the same formulation. Cases use different seeds. They do not establish three independent replications.','',
        'Rapid short steps require both more than 5 steps/s and a median lead under 30 cm. A pilot pass also requires at least 0.5 fewer steps/s, at least 5 cm more lead and no new hard landings on matched starts. A hard landing requires a load statistic above 4 BW. The impact baseline encourages swing clearance and does not directly reward impact force.',
        *compare,*observations,'','## Decision scope','',
        'These are development screens. Seed replication and independent motion review are pending. No case is promoted to Phase 5 by this run.','',
        '[Design](Protocol.json) · [Trials](Phase4E6-Episodes.csv) · [Paired gates](Phase4E6-Pairs.csv) · [Walking checks](Phase4E6-Checks.csv) · [Training](Phase4E6-Compute.csv)','']
    for key,rows in [('Compute',compute),('Episodes',episodes),('Checks',checks),('Pairs',pairs)]:table(target/f'Phase4E6-{key}.csv',rows)
    commit(target/'Protocol.json',(source/'study.json').read_text())
    commit(target/'Phase4E6-Report.md','\n'.join(summary))
    print('Raw scores, gates, seeds, steps and normalization hashes verified',len(episodes),doc['verdict'])
if __name__=='__main__':build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
