"""Validate saved comparisons and separate frozen probes from eligibility decisions."""
import json
from statistics import mean
from pathlib import Path
import csv
from hashlib import sha256
P=Path(__file__).resolve().parents[3]/'outputs/Train5080/Phase5-Focus'
D=P/'Diagnostics'
def read(s): return json.loads((P/s).read_bytes())
def data(k):
    a=read('Diagnostics/'+k+'.json')
    assert a['pin']==sha256((P/'manifest.json').read_bytes()).hexdigest()
    return a['data']
def ordered(rows): return [(r['start'],r['initial_hash'],r['order']) for r in rows]
def valid(rs):return [r for r in rs if r['gait']]
def stats(rs):
    good=valid(rs)
    return len(good),sum(r['maintained'] for r in good),mean(r['response_m_s'] for r in good),sum(r['joint'] for r in good)
counts=read('results.json')
assert counts['status']=='done' and not any(v['passed'] for v in counts['cases'].values())
rep=['# Walker2d · Why the two speed checks missed','',
     'Both protocols changed the learned policies. Short-step training did little to separate speeds. Toe training produced a much larger speed difference, but only one trial crossed the required threshold. The original decisions remain on hold.','',
     'The two selected training seeds are 710002 and 840001. Each case uses 20 matched starts, with the order of fast and slow commands reversed on alternate trials. All speeds are in m/s. A pass requires a valid walk, retention of the target repair, mean absolute speed error at most 0.15 and a fast minus slow gap of at least 0.15 on the same trial. Eligibility requires 16 passes.','',
     '## Official endpoints','',
     '| Case | Arm | Valid walks | Repair retained | Gap | Joint |','|---|---|---:|---:|---:|---:|']
allrows={};windows={};audit=[]
for t in ['Rapid','Toe']:
    initial=read('StartingPoints/'+t+'.json')
    starts=ordered(initial['score']['rows'])
    for arm in ['Start','Control','Variant']:
        key=t+'-'+arm
        s=initial['score'] if arm=='Start' else read(key+'/score.json')
        rs=s['rows']
        assert ordered(rs)==starts
        allrows[key]=rs
        windows[key]={r['start']:r for r in (initial['segments'] if arm=='Start' else read(key+'/segments.json')['segments']) if r['valid']}
        if arm=='Start':continue
        w,k,g,j=stats(rs)
        assert (w,k,g,j)==(s['walking'],s['maintained'],s['response_m_s'],s['joint'])
        state=read(key+'/state.json')
        assert state['iterations']==313 and state['adam_steps']-state['initial_adam']==78130
        assert state['checkpoints'][0]['weights']!=state['checkpoints'][-1]['weights']
        rep.append(f'| {t} | {arm} | {w}/20 | {k}/20 | {g:.4f} | {j}/20 |')
    u,v=[counts['jobs'][t+'-'+a] for a in ['Control','Variant']]
    assert all(u[x]==v[x] for x in ('initial','common_rollout','first_rollout'))
    assert read(t+'-Control/state.json')['checkpoints'][-1]['weights']!=read(t+'-Variant/state.json')['checkpoints'][-1]['weights']
rep += ['','All four fits completed 313 PPO updates and 78,130 optimizer steps each. Within each case the initial weights and first neutral rollout matched. The final weights differed. Both controls added the same number of transitions as their variants.','',
        '## Rapid · Both speeds fell together','',
        'The following comparison is restricted to the same 19 valid starts across all three policies. The remaining variant trial ended after 134 actions, before the first change of command.','',
        '| Policy | Slow | Fast | Gap |','|---|---:|---:|---:|']
rr=windows['Rapid-Variant']
assert len(rr)==19
for a in ['Start','Control','Variant']:
    row=windows['Rapid-'+a]
    lo,hi=[mean(mean(row[i][m]) for i in rr) for m in ('slow','fast')]
    rep.append(f'| {a} | {lo:.4f} | {hi:.4f} | {hi-lo:.4f} |')
for i in rr:
    assert all(mean(rr[i][k])<mean(windows['Rapid-Start'][i][k]) for k in ['slow','fast'])
x=read('Rapid-Variant/state.json')
assert x['slow_windows']==x['slow_penalty_steps']==454209
metrics=[[json.loads(s) for s in (P/('Rapid-'+arm)/'metrics.jsonl').read_text().splitlines()] for arm in ['Control','Variant']]
assert all(metrics[0][i]['reward']==metrics[1][i]['reward'] for i in range(5))
assert abs(metrics[0][5]['reward']-metrics[1][5]['reward']-metrics[1][5]['slow_penalty_sum']/6400)<1e-6
rep+=['','The 0.5× excess-speed charge applied on all 454,209 eligible training windows. It averaged %.4f reward units per eligible action. The first reward difference at update six matched the recorded charge. The extra term operates during slow commands and does not directly score the difference between two commands. Relative to the starting policy both speeds fell on all 19 common starts. Relative to Control, the fast speed fell while the slow speed rose slightly. The exact cause within the optimizer or reward mix remains unresolved.'%(x['slow_penalty_sum']/x['slow_windows']),'',
      '## Toe · A delayed response and a threshold effect','']
v=windows['Toe-Variant']
first,last=[[mean(r['fast'][i:i+5])-mean(r['slow'][i:i+5]) for r in v.values()] for i in (0,5)]
assert len(v)==20 and max(first)<.15<=min(last)
assert all(r['mae_m_s']<=.15 for r in allrows['Toe-Variant'])
assert all(a['response_m_s']>b['response_m_s'] and a['mae_m_s']<b['mae_m_s'] for a,b in zip(allrows['Toe-Variant'],allrows['Toe-Control']))
rep += [f'The speed gap increased and the speed error decreased on all 20 starts relative to Control. The mean gap in the first second of each command was {mean(first):.4f} (0/20 above or at 0.15). In the second second it was {mean(last):.4f} (20/20). Scoring uses the full two seconds. All 20 passed the error check, but only one passed the gap check.','',
        '## Frozen input check · exploratory only','',
        'The replay changes only the normalized command feature around its 1.30 reference. The physical commands, simulator start, test order, weights and running statistics stay fixed within each replay comparison. The same 20 trials had already informed the investigation. These checks do not change eligibility.','',
        '| Model | Input gain at replay | Walk | Repair retained | Gap | Joint |','|---|---:|---:|---:|---:|---:|']
for t in ['Toe','Rapid']:
    extra=data(t+'Gain')
    for a in (['Start','Control','Variant'] if t=='Toe' else ['Control','Variant']):
        key=t+'-'+a
        for gain in [1,2]:
            official=gain==(2 if key=='Toe-Variant' else 1)
            if official:rs=allrows[key]
            else:
                z=next(r for r in extra if r['gain']==gain and (r['step']==0 if a=='Start' else (r['key']==key and r['step']==2000000)))
                rs=z['rows']
                expected=read(t+'-Control/checkpoints.json')[0] if a=='Start' else read(key+'/checkpoints.json')[-1]
                assert expected['weights']==z['ref']['weights']
                assert ordered(rs)==ordered(allrows[key])
            w,k,g,j=stats(rs)
            rep.append(f'| {key} | {gain}× | {w} | {k} | {g:.4f} | {j} |')
            for r in rs:
                audit.append(dict(model=key,gain=gain,**{n:r[n] for n in ('start','order','steps','gait','maintained','mae_m_s','response_m_s','joint')}))
with (D/'ReplayTrials.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(audit[0]));writer.writeheader();writer.writerows(audit)
rep+=['','Toe-Control at 2× reached 18/20 in hindsight. Its 16th highest gap was just 0.1518. This is a narrow margin. Keeping gain at 2× during training and inference yielded 1/20. The old endpoint already produced a gap of 0.1380 at 2×, so the full observed improvement cannot be attributed to additional optimization.','',
      '## Intermediate policies · exploratory only','',
      'Each saved policy used its own training gain. The table reports the mean gap on valid walks and the joint pass count out of 20. No checkpoint replaced the final policy.','',
      '| Model | 505,600 | 1,004,800 | 1,504,000 | 2,000,000 |','|---|---:|---:|---:|---:|']
progress=data('Progress')
held=data('Held')
for key in held:
    stages=[a for a in progress if a['key']==key]
    assert len(stages)==3 and all(ordered(a['rows'])==ordered(allrows[key]) for a in stages)
    values=[stats(a['rows']) for a in stages]+[stats(allrows[key])]
    rep.append('| '+key+' | '+' | '.join(f'{g:.4f} ({j})' for w,k,g,j in values)+' |')
rep+=['','## Holding the command · timing diagnostic','',
      'Two replays share two seconds at 1.30 and exactly the same state at the switch. One holds 1.10 and the other holds 1.50 for six seconds. Reported gaps use completed pairs. This test removes direct reversals and changes duration, so it cannot serve as the official speed check.','',
      '| Policy | Complete pairs | 0–2 s | 2–4 s | 4–6 s |','|---|---:|---:|---:|---:|']
for k,rows in held.items():
    x=[r['gaps'] for r in rows if all(c['full'] for c in r['conditions'])]
    rep.append('| '+k+' | '+str(len(x))+' | '+' | '.join(f'{mean(v):.4f}' for v in zip(*x))+' |')
rep+=['','## Matched physical states','']
for t,rec in data('ActionResponse').items():
    x=[r['action_rms']['2' if t=='Toe' else '1'] for r in rec['records'] if r['step']==2000000]
    rep.append(f"{t} at {'2' if t=='Toe' else '1'}× on {rec['states']:,} control states. Changing only the command produced an RMS difference of {x[0]:.4f} in Control and {x[1]:.4f} in Variant across the six actions. These measurements describe sensitivity, not a direct measure of forward speed.")
    rep.append('')
rep+=['[Original results](../Summary.md) · [Replay trials](ReplayTrials.csv) · [Timing](Held.json) · [Intermediate policies](Progress.json) · [Matched states](ActionResponse.json) · [Toe replays](ToeGain.json) · [Rapid replays](RapidGain.json)']
(D/'Report.md').write_text('\n'.join(rep)+'\n',encoding='utf8')
print(D/'Report.md')
