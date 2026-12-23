"""Read archived paired data. Recheck decisions and report original and continuation runs separately."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import mean
import json,csv
HOME=Path(__file__).resolve().parent
ROOT=HOME.parents[2]/'outputs/Train5080'
P=ROOT/'Phase5-Focus'
D=ROOT/'Phase67-Focus'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:sha256(p.read_bytes()).hexdigest()
labels={'Rapid':'Rapid short steps','Toe':'Persistent toe support'}
nums={'Rapid':710002,'Toe':840001}
fmt=lambda x:'—' if x is None else f'{x:.4f}'
def avg(xs):
    a=list(xs)
    return mean(a) if a else None
def table(path,rs):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)

def generate():
    for f,base in [(P,HOME.parent/'p5focus/src'),(D,HOME/'src')]:
        for k,v in read(f/'manifest.json').items():
            assert sha((D if k=='pilot.json' else base)/k)==v,k
    q=read(P/'results.json')
    assert q['manifest']==sha(P/'manifest.json') and q['status']=='done' and q['verified_steps']==8_000_000
    assert q['baseline_sha256']==sha(ROOT/'Phase5-AB/results.json')
    elapsed=datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])
    rows=[]; deltas=[]; gauges=[]; eligibility=[]; trials=[]; histories=[]
    for idx,(t,seed) in enumerate(nums.items(),1):
        names=['Start','Control','Variant']; label=labels[t]
        source=read(P/'StartingPoints'/(t+'.json'))
        grant=read(D/(t+'.gate.json'))
        prev=read(ROOT/'Phase5-AB'/({'Rapid':'Rapid-A','Toe':'Toe-B'}[t])/'checkpoints.json')[-1]
        assert all(source['prior'][k]==v for k,v in prev.items())
        paired=[]; valid={}; checks={}
        for name in names:
            if name=='Start':
                score=source['score']; vs=source['segments']
            else:
                key=t+'-'+name; root=P/key
                state=read(root/'state.json'); cfg=read(root/'config.json')
                score=read(root/'score.json'); summary=read(root/'summary.json')
                vel=read(root/'segments.json');vs=vel['segments']
                assert score['trace_sha256']==summary['trace_sha256']==vel['trace']
                assert sha(root/'score.json')==grant['probes'][name]
                assert cfg['seed']==state['seed']==seed and cfg['lr']==.000075
                assert cfg['tracking_multiplier']==(1.0 if t=='Rapid' else 1.5)
                assert cfg['command_gain']==(2. if key=='Toe-Variant' else 1.)
                assert cfg['slow_penalty_weight']==(.5 if key=='Rapid-Variant' else 0.)
                assert (state['slow_penalty_steps']>0)==(key=='Rapid-Variant')
                assert cfg['source']==source['prior'] and state['initial']==prev['weights']
                assert cfg['envs']==128 and cfg['batch_size']==256 and cfg['epochs']==10
                assert cfg['reset_base']==59000000+idx*10000 and cfg['target_ramp_steps']==0
                assert cfg['manifest']==q['manifest']
                assert state['command_steps']==state['changed_target_steps']>0
                assert state['steps']==2_000_000 and state['iterations']==313
                assert state['adam_steps']-state['initial_adam']==78130
                assert [k['steps'] for k in read(root/'checkpoints.json')]==[0,505600,1004800,1504000,2000000]
                assert summary['independently_rescored']
                for k in ['walking','maintained','tracking','joint','symptom_n','unscored']:
                    assert q['jobs'][key][k]==score[k]==state[k]==summary[k]
            samples=score['rows']
            assert len({r['start'] for r in samples})==20
            assert len(samples)==20 and [(x['start'],x['order']) for x in samples]==[(58000000+idx*10000+n,n%2) for n in range(20)]
            paired.append([(r['start'],r['initial_hash'],r['order']) for r in samples])
            bystart={r['start']:r for r in vs}
            assert len(bystart)==sum(x['full'] for x in samples)
            for r in samples:
                assert r['maintained']==(r['gait'] and r['symptom'] is False)
                assert r['tracking']==(r['gait'] and r['mae_m_s']<=.15 and r['response_m_s']>=.15)
                assert r['joint']==(r['maintained'] and r['tracking'])
                trial=dict(case=t,seed=seed,arm=name,**{k:r[k] for k in ['start','order','steps','full','gait','symptom','maintained','mae_m_s','response_m_s','tracking','joint','terminated']})
                if r['full']:
                    v=bystart[r['start']]
                    assert v['valid']==r['gait']
                    assert abs(mean(v['fast'])-mean(v['slow'])-r['response_m_s'])<1e-9
                    for j in range(10):
                        histories.append(dict(case=t,seed=seed,arm=name,start=r['start'],valid=r['gait'],first=v['first'],block_end_s=(j+1)/5,slow=v['slow'][j],fast=v['fast'][j]))
                trials.append(trial)
            good=[x for x in samples if x['gait']]
            valid[name]={x['start']:x['response_m_s'] for x in good}
            w=len(good); k=sum(x['maintained'] for x in samples); j=sum(x['joint'] for x in samples)
            assert (w,k,j)==(score['walking'],score['maintained'],score['joint'])
            checks[name]=j>=16
            gap=avg(valid[name].values())
            rows.append(f"| {label} | {name} | {w} | {k} | {fmt(score['mae_m_s'])} | {fmt(gap)} | {j} |")
            speeds=[x for x in vs if x['valid']]
            lo,hi=(avg(mean(x[y]) for x in speeds) for y in ['slow','fast'])
            early,late=(avg(mean(x['fast'][i:i+5])-mean(x['slow'][i:i+5]) for x in speeds) for i in [0,5])
            gauges.append(f"| {label} | {name} | {fmt(lo)} | {fmt(hi)} | {fmt(early)} | {fmt(late)} | {sum(x>=.15 for x in valid[name].values())} |")
            print(t,name,w,k,j,fmt(gap),fmt(lo),fmt(hi),fmt(early),fmt(late))
        assert paired[0]==paired[1]==paired[2]
        for left,right in [('Control','Start'),('Variant','Control')]:
            keys=sorted(set(valid[left]) & set(valid[right]))
            diff=avg(valid[left][i]-valid[right][i] for i in keys)
            deltas.append(f'| {label} | {left} − {right} | {len(keys)} | {fmt(diff)} |')
        a,b=[q['jobs'][t+'-'+x] for x in ['Control','Variant']]
        assert a['initial']==b['initial'] and a['common_rollout']==b['common_rollout'] and a['first_rollout']==b['first_rollout']
        assert all(q['cases'][t][x]==checks[x] for x in names[1:])
        arms=[x for x in names[1:] if checks[x]]
        assert grant['passed_arms']==arms and grant['eligible']==q['cases'][t]['passed']==bool(arms)
        eligibility.append(f"- **{label}** · "+('Eligible via '+', '.join(arms) if arms else 'Held. Neither arm reached 16 joint successes.'))
    assert len(trials)==120
    table(P/'Trials.csv',trials)
    table(P/'SpeedWindows.csv',histories)
    report=['# Walker2d · Testing slow-command penalties and command sensitivity','',f'Four continuations across two matched pairs added 8 million steps in {elapsed}, including endpoint checks. Each direction uses a single selected training seed. The 20 evaluation starts are repeated trials per policy.','',*eligibility,'',
    '## Endpoint results','',
    'Start shows the frozen 4M adaptation checkpoint on the same 20 test starts. Control and Variant each resumed it for 2M steps. Rapid resumed Rapid-A and Toe resumed Toe-B. Only the two continuations determine eligibility.','',
    'Rapid changes the penalty for exceeding the slow command. Toe changes the gain on the speed input. Gait and target-specific repair checks stay fixed.','',
    '| Case | Policy | Walk /20 | Repair kept /20 | Speed MAE (m/s) | Fast − slow (m/s) | Joint /20 |','|---|---|---:|---:|---:|---:|---:|',*rows,'',
    'Joint success requires valid gait, no original target event, speed MAE ≤ 0.15 m/s and fast minus slow ≥ 0.15 m/s on the same trial. The threshold is 16 successes out of 20. Speed means use valid walks only. Invalid walks provide no evidence of repair retention.','',
    '## Within-start differences','',
    '| Case | Comparison | Valid pairs | Change in speed response (m/s) |','|---|---|---:|---:|',*deltas,'',
    'The two policies must both walk validly on a given start to enter a paired mean. Control minus Start estimates the change after further training under the prior settings. Variant minus Control compares settings at an equal budget. Differences apply only to the selected cases.','',
    '## Timing of the response','',
    '| Case | Policy | Slow speed | Fast speed | Gap in first second | Gap in second second | Gap ≥ 0.15 |','|---|---|---:|---:|---:|---:|---:|',*gauges,'',
    'Speeds are in m/s. Commands were 1.10 and 1.50 m/s for two seconds each. The within-block breakdown is diagnostic. Eligibility uses each entire block.','',
    'The review checked shared initialization, pre-update states and actions, optimizer step counts, test start states, command order and telemetry digests. No Phase 6 or 7 outcomes enter the screening decisions.','',
    '[Training protocol](Protocol.md) · [Per-trial results](Trials.csv) · [0.2-second windows](SpeedWindows.csv) · [Raw fit records](results.json) · [Comparison plan](../Phase67-Focus/Protocol.md)','']
    (P/'Summary.md').write_text('\n'.join(report).replace('Gap in first second | Gap in second second','Gap at 0–1 s | Gap at 1–2 s'),encoding='utf8')
if __name__=='__main__':generate()
