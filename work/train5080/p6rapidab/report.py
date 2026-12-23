"""Produce the English trial sheet and matched summary from frozen endpoint scores."""
from link_ab import out,digest
import csv,json,statistics,collections
from datetime import datetime
def load(f):return json.loads(f.read_bytes())
def avg(xs):
 xs=list(xs)
 return statistics.mean(xs) if xs else None
def n(x):return 'n/a' if x is None else f'{x:.4f}'
plan=load(out/'plan.json')
info=load(out/'results.json')
parent=out.parent/'Phase6-V2'/'Rapid-V2'
prior=load(parent/'score.json')
time=(datetime.fromisoformat(info['ended'])-datetime.fromisoformat(info['start'])).total_seconds()
assert info['pairing_verified'] and len(prior['rows'])==20
labels=['Rapid-V2','Rapid-A','Rapid-B']
data={}
for key in labels:
 path=(out/key if key!='Rapid-V2' else parent)
 score=load(path/'score.json')
 check=load(path/'verified.json')
 assert digest((path/'score.json').read_bytes())==check['score_hash'] and len(score['rows'])==20
 windows=load(path/'windows.json') if key!='Rapid-V2' else None
 speeds=load(parent/'speeds.json') if key=='Rapid-V2' else None
 rows=[]
 for row,old in zip(score['rows'],prior['rows']):
  assert all(row[f]==old[f] for f in ['start','initial_hash','order'])
  idx=str(row['start'])
  slow=fast=first=last=None
  if row['full']:
   if windows is not None:
    slow=avg(windows[idx]['slow']);fast=avg(windows[idx]['fast'])
    first=avg(windows[idx]['slow'][:5]);last=avg(windows[idx]['slow'][5:])
   else:slow,fast=speeds[idx]
   assert abs(fast-slow-row['response_m_s'])<1e-8
  valid=row['gait']
  issues=[]
  if not row['full']:issues=['Early end']
  elif not valid:
   issues=[s for s in ['pace','upright','balanced','alternating','low_slip','drag_ok','period_ok','lead_ok','symmetry_ok','clearance_ok'] if not row.get(s,True)] or ['Gait']
  else:
   if row['symptom'] is not False:issues.append('Short steps' if row['symptom'] else 'Unscored')
   if row['mae_m_s']>.15:issues.append('High MAE')
   if row['response_m_s']<.15:issues.append('Low gap')
  assert row['joint']==(not issues)
  rows.append(dict(policy=key,start=row['start'],order='slow first' if row['order']==0 else 'fast first',seconds=row['seconds'],valid_walk=valid,
   rapid_short_steps=row['symptom'] if valid else None,slow_m_s=slow,fast_m_s=fast,gap_m_s=row['response_m_s'],mae_m_s=row['mae_m_s'],joint_pass=row['joint'],
   outcome=' + '.join(issues) or 'Pass',slow_first_s_m_s=first,slow_last_s_m_s=last,step_hz=row.get('step_hz'),placement_m=row.get('placement_m'),
   secondary_flight=row.get('excess_flight') if valid else None,secondary_toe=row.get('persistent_toe') if valid else None))
 data[key]=rows
 assert sum(r['joint_pass'] for r in rows)==check['joint']
 assert check['passed']==(check['joint']>=16 and check['unscored']==0 and check['symptom_n']*10<=check['walking'])
 print(key,'outcomes',collections.Counter(r['outcome'] for r in rows))
 print('per-order',score['orders'])
with (out/'Trials.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(data[labels[0]][0])); w.writeheader()
 for label in labels:w.writerows(data[label])
lines=['# Phase 6 · Rapid short steps · Paired continuation','',
 f'Both policies started at Rapid-V2 (10M) and added 2M transitions each. Parallel training, evaluation and verification took {int(time//60)} min {int(time%60)} s. The same 20 starts were used for every policy. A kept the original reward. B reduced only the extra foot-placement bonus during slow overspeed.',
 '', '## Frozen endpoints','',
 '| Policy | Walk /20 | Rapid faults / valid walks | Slow | Fast | Gap | MAE | Joint /20 | Decision |',
 '|---|---:|---:|---:|---:|---:|---:|---:|---|']
for label in labels:
 row=data[label]
 valid=[r for r in row if r['valid_walk']]
 met=' | '.join(n(avg(r[k] for r in valid)) for k in ['slow_m_s','fast_m_s','gap_m_s','mae_m_s'])
 check=load((out/label if label!='Rapid-V2' else parent)/'verified.json')
 lines.append(f"| {label} | {len(valid)} | {check['symptom_n']}/{len(valid)} | {met} | {check['joint']} | {'Pass' if check['passed'] else 'Hold'} |")
 print(lines[-1])
 print('mean frequency/placement',*[n(avg(r[k] for r in valid)) for k in ['step_hz','placement_m']])
lines+=['','Speeds are in m/s and averaged over valid walks. Target speeds were 1.10 and 1.50. Each joint pass requires a valid walk without rapid short steps, MAE ≤ 0.15 and a gap ≥ 0.15 in that trial. At least 16 joint passes and at most 10% target faults among fully measured valid walks are required.','',
 '## Reasons for misses','']
for label in labels:
 rows=data[label]
 counts=collections.Counter(r['outcome'] for r in rows if not r['joint_pass'])
 issues=', '.join(str(k)+' ('+str(v)+')' for k,v in counts.items()) or 'none'
 valid=[r for r in rows if r['valid_walk']]
 lines.append(f"- {label} · {issues}. Secondary flags among {len(valid)} walks included {sum(bool(r['secondary_flight']) for r in valid)} for flight and {sum(bool(r['secondary_toe']) for r in valid)} for toe walking.")
 print(lines[-1])
a,b=data['Rapid-A'],data['Rapid-B']
pairs=[(x,y) for x,y in zip(a,b) if x['valid_walk'] and y['valid_walk']]
win=sum(y['joint_pass'] and not x['joint_pass'] for x,y in zip(a,b))
loss=sum(x['joint_pass'] and not y['joint_pass'] for x,y in zip(a,b))
lines+=['','## Direct comparison','',f'Across the 20 starts, B gained {win} joint passes and lost {loss} relative to A. For the {len(pairs)} starts where both walked, the table below isolates the matched speed differences.','',
 '| Metric (m/s) | A | B | B minus A |','|---|---:|---:|---:|']
for field,name in [('slow_m_s','Slow'),('fast_m_s','Fast'),('gap_m_s','Speed gap'),('mae_m_s','MAE'),('slow_first_s_m_s','Slow, first second'),('slow_last_s_m_s','Slow, final second')]:
 vals=[avg(p[i][field] for p in pairs) for i in (0,1)]
 diff=avg(y[field]-x[field] for x,y in pairs)
 lines.append(f'| {name} | {n(vals[0])} | {n(vals[1])} | {n(diff)} |')
 print(lines[-1])
lines.append('')
for field,name,f in [('slow_m_s','slow-target error',lambda r:abs(r['slow_m_s']-1.10)),('gap_m_s','gap shortfall',lambda r:max(0.,.15-r['gap_m_s']))]:
 better=sum(f(y)<f(x) for x,y in pairs)
 lines.append(f'B reduced {name} in {better} of {len(pairs)} paired valid trials.')
 print(lines[-1])
assert all(r['valid_walk'] and r['rapid_short_steps'] is False for r in a+b)
miss=[r for r in b if not r['joint_pass']]
assert miss and all(r['outcome']=='High MAE' for r in miss)
lines[2:2]=[f"**Both arms remain below 16/20.** B passed {len(b)-len(miss)}/20 trials and A passed {sum(r['joint_pass'] for r in a)}/20. All B trials met the speed-gap threshold. Its {len(miss)} misses exceeded the per-trial MAE limit. Neither arm showed rapid short steps on any of the 20 starts.",'']
lines+=['','## Speed errors by command','',
 'Each trial contributes 35 windows of 0.2 s after the first second is excluded. Slow and fast commands contribute 10 windows each. Neutral contributes 15. Each percentage is the share of absolute error within that row. The split by outcome is descriptive.','',
 '| Trials | Slow MAE (share) | Neutral MAE (share) | Fast MAE (share) | Overall MAE |',
 '|---|---:|---:|---:|---:|']
for arm,name,subset in [('Rapid-A','A overall',a),('Rapid-B','B overall',b),('Rapid-B','B passes',[r for r in b if r['joint_pass']]),('Rapid-B','B misses',miss)]:
 windows=load(out/arm/'windows.json')
 total=sum(r['mae_m_s']*35 for r in subset)
 values=[]
 check_sum=0
 for cue,target,count in [('slow',1.10,10),('neutral',1.30,15),('fast',1.50,10)]:
  errs=[abs(v-target) for r in subset for v in windows[str(r['start'])][cue]]
  assert len(errs)==len(subset)*count
  check_sum+=sum(errs)
  values.append(f'{n(avg(errs))} ({sum(errs)/total:.1%})')
 assert abs(total-check_sum)<1e-7
 lines.append(f"| {name} ({len(subset)}) | "+' | '.join(values)+f" | {n(avg(r['mae_m_s'] for r in subset))} |")
lines+=['',f"B reduced average tracking error by {1-avg(r['mae_m_s'] for r in b)/avg(r['mae_m_s'] for r in a):.1%} relative to A. During B’s six misses, slow speed averaged {n(avg(r['slow_m_s'] for r in miss))} m/s against 1.10. Errors during the other commands also contributed. The group mean cannot replace the per-trial check.",'',
 '| B missed start | Command order | MAE | Excess over 0.15 | Speed gap |',
 '|---|---|---:|---:|---:|']
for r in sorted(miss,key=lambda t:t['mae_m_s']):
 lines.append(f"| {r['start']} | {r['order']} | {n(r['mae_m_s'])} | {n(r['mae_m_s']-.15)} | {n(r['gap_m_s'])} |")
st=[load(out/t/'state.json') for t in labels[1:]]
assert all(x['iterations']==313 and x['steps']==2000000 for x in st)
assert st[0]['discount_hits']==0 and st[1]['discount_hits']>0
frac=st[1]['discount_sum']/st[1]['placement_sum']
lines+=['','## Verification and scope','',
 f'The initial policy, normalization statistics, optimizer state and first rollout hashes matched. A applied no discount. The B adjustment removed {frac:.1%} of the accumulated slow-cue placement bonus during training. The scorer rechecked each saved trace. We also recomputed MAE and speed gaps from the archived 125 Hz positions.',
 '', 'These are fixed-seed development results. The 20 starts measure two trained policies. Retraining variability was not tested. The comparison with the parent also includes a simulator restart. The secondary detectors do not enter the Rapid decision.',
 '', '[All trial records](Trials.csv) · [Protocol](Protocol.md) · [Verification summary](results.json)']
(out/'Results.md').write_text('\n'.join(lines)+'\n')
