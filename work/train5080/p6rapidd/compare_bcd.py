"""Assemble the three frozen, matched Rapid endpoints without scheduling work."""
from report import (OUT, HASHES, ORDERS, by_order, endpoint, matched, panel, passes, reasons, save, speed_table)
from collections import Counter
from statistics import mean
from pathlib import Path
root=OUT.parent
dest=root/'Phase6-Rapid-BCD'
dest.mkdir(exist_ok=True)
data={}
meta={}
checks=[]
groups=[]
split=[]
allrows=[]
for name,sub,coef in [('B','AB',1.25),('C','C',1.50),('D','D',1.50)]:
 label='Rapid-'+name
 orig,_,check,state,cfg=endpoint(root/('Phase6-Rapid-'+sub)/label,coef)
 swap,_,recheck=panel(root/(f'Phase6-Rapid-{name}-Order'),label,'Swapped')
 cfg['adjustment'].pop('discount_slope')
 checks.append((cfg,[state[k] for k in HASHES]))
 assert checks[-1]==checks[0]
 opp={r['start']:r for r in swap}
 assert len(opp)==20 and set(opp)==set(check['starts'])
 for t in orig:
  z=opp[t['start']]
  assert t['initial_hash']==z['initial_hash'] and t['order']!=z['order']
 x=orig+swap
 data[name]=x
 a,b=[{t['start']:t['joint_pass'] for t in by_order(x,order)} for order in ORDERS]
 ct=Counter((a[k],b[k]) for k in a)
 meta[name]=(orig,swap,ct)
 groups.extend([(name+' · Original',orig),(name+' · Swapped',swap)])
 allrows.extend(x)
 assert len(matched(data['B'],x))==40
for order in ORDERS:
 for name,rows in data.items():
  s=by_order(rows,order)
  split.append((name+' · '+order,s))
lines=['# Phase 6 · Rapid short steps · B, C and D','',
       'B and C each passed 24 of 40 trials. B had the same pass count in both orders. C passed every slow-first start and four fast-first starts. D passed 18 of 40 trials. None reached the required 16 of 20 on the original panel.',
       '', '## Decisions and paired outcomes','',
       '| Policy | Original /20 | Swapped /20 | Slow first /20 | Fast first /20 | Total /40 | Both orders /20 | Slow first only | Fast first only | Neither |',
       '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for name,rows in data.items():
 a,b,ct=meta[name]
 lines.append('| '+name+' | '+' | '.join(map(str,[passes(a),passes(b),*[passes(by_order(rows,o)) for o in ORDERS],passes(rows),ct[True,True],ct[True,False],ct[False,True],ct[False,False]]))+' |')
lines+=['','The original 20 trials determine the decision. Reversing the commands reuses the same starts for diagnosis. The last four columns count matched starts. Each start appears once per order for each policy.','',
 '## Missed criteria across both orders','']
for k,rows in data.items():
 lines.append(f'- {k} · {reasons(rows)}. Valid walks {sum(x["valid_walk"] for x in rows)}/40.')
lines+=['','## Results by command order','',*speed_table(split),'','## Results by evaluation panel','',*speed_table(groups),'',
 'Speeds, gaps and mean absolute errors (MAE) are in m/s and use valid walks. Slow 1st s and Slow 2nd s split the two seconds of the slow command. Rapid, Flight and Toe count flagged valid walks. Only Rapid enters the decision.',
 '', '## Evaluation design','',
 'The frozen policies used the same Rapid-V2 starting point at 10M steps, followed by 2M steps each with seed 710002. Initial weights, normalization, optimizer state, first rollouts and evaluation initial states matched. B and C used slow overspeed discount slopes of 1.25 and 1.50 with a 50% cap. D retained C’s slope and added a first-second fast-to-slow tracking bonus.',
 '', 'Each 8 s trial began and ended at 1.30 m/s. The middle two blocks targeted 1.10 and 1.50 m/s in opposite orders. A pass requires valid gait, no rapid short steps, MAE ≤ 0.15 and a speed gap ≥ 0.15 in that trial. The original panel requires 16 joint passes, complete measurements and at most 10% Rapid flags among valid walks.',
 '', 'Command order changes both the preceding speed and the time of the slow block. These fixed-seed development results do not establish variability across training runs.','',
 '[All 120 trial records](Trials.csv) · [B vs C](../Phase6-Rapid-C/Results.md) · [C vs D](../Phase6-Rapid-D-Order/Results.md)']
save(dest,allrows,lines)
for name,rows in data.items():
 valid=[r for r in rows if r['valid_walk']]
 print(name,Counter(r['outcome'] for r in rows),[round(mean(r[f+'_m_s'] for r in valid),5) for f in ('slow','fast','gap','mae')])
 for o in ORDERS:print(o, reasons(by_order(rows,o)))
