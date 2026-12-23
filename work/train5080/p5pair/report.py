"""Check every fresh start against the locked speed rules, then write tables in English."""
import csv
from statistics import mean
from datetime import datetime
from link5 import out as P,here as HOME,json,hashlib
from pathlib import Path
D=P.parent/'Phase67-Pair'
F=P.parent/'Phase5-Focus'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fmt(x):return '—' if x is None else f'{x:.4f}'
def avg(v):
    x=list(v)
    return mean(x) if x else None
def save(name,rows):
    with (P/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def generate():
    q=read(P/'results.json')
    assert q['status']=='done' and q['verified_steps']==q['planned_steps']==2_000_000
    assert q['manifest']==sha(P/'manifest.json') and q['baseline_sha256']==sha(F/'results.json')
    for k,h in read(P/'manifest.json').items():
        assert sha(HOME/'src'/k)==h
    elapsed=datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])
    toe_notes=[]; lines=[]; tim=[]; diffs=[]; trials=[]; windows=[]; gate=[]; shortfall=[]
    for idx,(t,seed) in enumerate([('Rapid',710002),('Toe',840001)],1):
        grant=read(D/(t+'.gate.json'))
        assert grant['pilot']==q['manifest'] and all(grant['checks'][k] for k in ('preserve','parity','review','archive'))
        prior=read(F/(t+'-Control')/'checkpoints.json')[-1]
        parent=read(F/(t+'-Control')/'state.json')
        base=read(F/(t+'-Control')/'config.json')
        match=[]; moments={};passed=[]
        for a in ('Control','Variant'):
            key=t+'-'+a; folder=P/key
            record=read(folder/'score.json'); s=read(folder/'state.json')
            cfg=read(folder/'config.json'); vs=read(folder/'segments.json')
            assert cfg['seed']==seed==s['seed'] and cfg['manifest']==q['manifest']
            assert cfg['command_gain']==(2 if key=='Toe-Variant' else 1)
            assert cfg['speed_penalty_weight']==(2 if key=='Rapid-Variant' else 0)
            assert grant['probes'][a]==sha(folder/'score.json')
            assert record['trace_sha256']==vs['trace']==read(folder/'summary.json')['trace_sha256']
            assert all(s[x]==parent[x] for x in ['initial','first_rollout','common_rollout'])
            if key=='Rapid-Variant':
                assert all(cfg[k]==base[k] for k in ('seed','source','envs','batch_size','workers','epochs','reset_base','lr','steps','tracking_multiplier','rollout'))
                assert s['steps']==2000000 and s['iterations']==313 and s['adam_steps']-s['initial_adam']==78130
                assert s['slow_penalty_steps']>0 and s['fast_penalty_steps']>0
            else:
                assert cfg['steps']==s['steps']==s['iterations']==0 and s['frozen_weights']==prior['weights']
                assert all(cfg['source'][k]==v for k,v in prior.items())
                if key=='Toe-Variant':assert s['matching_prefixes']==20
            rs=record['rows']; starts=[60000000+idx*10000+i for i in range(20)]
            assert [r['start'] for r in rs]==starts and not set(starts).intersection(base['eval_starts'])
            assert [r['order'] for r in rs]==[0,1]*10
            match.append([r['initial_hash'] for r in rs])
            series={v['start']:v for v in vs['segments']}
            valid=[r for r in rs if r['gait']]
            moments[a]={r['start']:r for r in valid}
            for r in rs:
                assert r['joint']==(r['gait'] and r['symptom'] is False and r['mae_m_s']<=.15 and r['response_m_s']>=.15)
                summary=dict(case=t,seed=seed,arm=a,**{k:r[k] for k in ('start','order','steps','gait','symptom','maintained','mae_m_s','response_m_s','tracking','joint')})
                if r['full']:
                    v=series[r['start']]
                    assert abs(mean(v['fast'])-mean(v['slow'])-r['response_m_s'])<1e-9
                    for j in range(10):
                        windows.append(dict(case=t,seed=seed,arm=a,start=r['start'],gait=r['gait'],block_end_s=(j+1)/5,slow=v['slow'][j],fast=v['fast'][j]))
                trials.append(summary)
            w=len(valid); k=sum(r['maintained'] for r in rs); j=sum(r['joint'] for r in rs)
            assert (w,k,j)==(record['walking'],record['maintained'],record['joint'])
            if j>=16:passed.append(a)
            lo,hi=[avg(mean(series[r['start']][field]) for r in valid) for field in ('slow','fast')]
            lines.append(f"| {t} | {a} | {w} | {k} | {fmt(lo)} | {fmt(hi)} | {fmt(record['mae_m_s'])} | {fmt(record['response_m_s'])} | **{j}** |")
            gaps=[[mean(series[r['start']]['fast'][i:i+5])-mean(series[r['start']]['slow'][i:i+5]) for r in valid] for i in (0,5)]
            tim.append(f"| {t} | {a} | {fmt(avg(gaps[0]))} | {fmt(avg(gaps[1]))} | {sum(r['response_m_s']>=.15 for r in valid)} |")
            if a=='Variant':
                misses=[r for r in valid if r['response_m_s']<.15]
                shortfall.append(f"- **{t}** · {20-w} invalid walks. Of {w} valid walks, {w-k} did not demonstrate repair retention, {sum(r['mae_m_s']>.15 for r in valid)} missed the error limit and {len(misses)} missed the speed gap.")
        assert match[0]==match[1] and grant['passed_arms']==passed and grant['eligible']==bool(passed)==q['cases'][t]['passed']
        gate.append(f"- **{t}** · "+('Eligible via '+', '.join(passed) if passed else 'Held at Phase 5'))
        pairs=sorted(set(moments['Control'])&set(moments['Variant']))
        change=[moments['Variant'][i]['response_m_s']-moments['Control'][i]['response_m_s'] for i in pairs]
        if t=='Toe':
            lowest=sorted(r['response_m_s'] for r in moments['Variant'].values() if r['response_m_s']<0.15)
            assert len(lowest)==6 and len(pairs)==20 and all(v>0 for v in change)
            assert all(r['mae_m_s']<moments['Control'][i]['mae_m_s'] for i,r in moments['Variant'].items())
            toe_notes=['All 20 Toe trials improved both their speed gap and mean absolute error relative to unit gain. The six gaps below the threshold were '+', '.join(f'{v:.6f}' for v in lowest)+' m/s. The group mean exceeded 0.15 but only 14 individual trials crossed the threshold.','']
        diffs.append(f"- **{t}** · On {len(pairs)} shared valid starts the mean change in speed gap was {fmt(avg(change))} m/s. The gap increased on {sum(v>0 for v in change)} starts.")
    assert len(trials)==80
    save('Trials.csv',trials);save('SpeedWindows.csv',windows)
    text=['# Walker2d · Directional speed training and a frozen input check','',*gate,'',
          f'One 2M-step continuation and three frozen evaluations took {elapsed}. Every policy was scored on 20 fresh starts. All speeds are in m/s.','',
          '| Case | Arm | Walk | Repair kept | Slow | Fast | MAE | Fast − slow | Joint |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|',*lines,'',
          'The threshold is 16 joint successes. In each trial the walker must walk validly, retain its own repair, keep mean absolute speed error at or below 0.15 and produce a fast minus slow gap of at least 0.15. Speeds are averaged over valid walks. All decisions use unrounded individual values.','',
          '## Variant checks','',*shortfall,'','Failure counts may overlap. A trial with invalid gait cannot establish repair retention.','',
          '## Paired changes','',*diffs,'',
          'Rapid uses training seed 710002 and a matched 2M-step archived control. The new policy was trained from the same Rapid-A endpoint, adding a coefficient of 2 for slow overspeed and fast underspeed. This checks a combined change. Both the original optimizer state and first neutral rollout matched.','',
          'Toe uses training seed 840001. Both arms replayed the same frozen Toe-Control checkpoint. Only the gain on the normalized command deviation changed, from 1 to 2. The first 250 actions matched on all starts. The 18/20 result from earlier exploratory replays was excluded. The new panel tests additional initial states with this fixed model.','',
          *toe_notes, '## Speed response timing','',
          '| Case | Arm | Gap at 0–1 s | Gap at 1–2 s | Full gap ≥ 0.15 |','|---|---|---:|---:|---:|',*tim,'',
          'The timing split is descriptive. Only the full two-second command intervals enter the decision. Each case uses a single fixed training seed. These tests establish no estimate of recurrence under later reward edits.','',
          '[Protocol](Protocol.md) · [Trials](Trials.csv) · [Speed windows](SpeedWindows.csv) · [Run records](results.json) · [Next-stage protocol](../Phase67-Pair/Protocol.md)','']
    print(*gate,*lines,*tim,*diffs,sep='\n')
    (P/'Summary.md').write_text('\n'.join(text),encoding='utf8')
if __name__=='__main__':generate()
