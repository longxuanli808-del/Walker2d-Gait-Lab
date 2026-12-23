"""Audit the frozen-policy speed probes from locally saved results. No network required."""
from pathlib import Path
from statistics import mean
import json,csv,hashlib
HERE=Path(__file__).resolve().parent
P=HERE.parents[2]/'outputs/Train5080/Phase5-AB'
D=P/'Diagnostics'
read=lambda p:json.loads(p.read_bytes())
hold=read(D/'HeldCommands.json')
sensitivity=read(D/'SameState.json')
gain=read(D/'DiagnosticOnlyInputGain2.json')
fields=[]; endpoints=[]; long=[]; action=[]; doubled=[]
cases=['Rapid-A','Rapid-B','Toe-A','Toe-B','Flight-B']
def avg(items):
    return mean(list(items))
signed={}
for k in cases:
    p=P/k
    s=read(p/'score.json')
    cfg=read(p/'config.json')
    original={r['start']:r for r in s['rows']}
    valid=[r for r in s['rows'] if r['gait']]
    v=read(p/'segments.json')
    assert v['trace']==s['trace_sha256']
    u={x['start']:x for x in v['segments'] if x['valid']}
    assert set(u)=={r['start'] for r in valid}
    lo=avg(avg(x['slow']) for x in u.values());hi=avg(avg(x['fast']) for x in u.values())
    assert abs(hi-lo-s['response_m_s'])<1e-8
    signed[k]={r['start']:r['response_m_s'] for r in valid}
    endpoints.append(f"| {k} | {len(valid)} | {s['maintained']} | {lo:.4f} | {hi:.4f} | {hi-lo:.4f} | {max(signed[k].values()):.4f} | {s['joint']} |")
    assert cfg['eval_starts']==[x['start'] for x in hold[k]]
    trio=[x['conditions'] for x in hold[k] if all(a['full'] for a in x['conditions'])]
    assert all([a['cmd'] for a in group]==[1.1,1.3,1.5] and len({a['switch'] for a in group})==1 for group in trio)
    gaps=[avg(avg(row[2]['speeds'][i:i+2])-avg(row[0]['speeds'][i:i+2]) for row in trio) for i in [2,4,6]]
    long.append(f"| {k} | {len(trio)} | "+' | '.join(f'{x:.4f}' for x in gaps)+' |')
    m=sensitivity[k]
    assert m['n_states']==175*len(valid)
    final=m['checkpoints'][-1]
    assert final['same_action_max_error']<.0001
    mean_change=avg(r['mean_progress_change'] for r in m['progress'])
    action.append(f"| {k} | {m['n_states']} | {final['action_rms']:.4f} | {100*avg(r['active_fraction'] for r in m['progress']):.2f}% | {mean_change:.5f} |")
    if k in gain:
        z=gain[k]
        assert len(z['rows'])==20
        assert all(x['initial_hash']==original[x['start']]['initial_hash'] and x['order']==original[x['start']]['order'] for x in z['rows'])
        doubled.append(f"| {k} | {hi-lo:.4f} | {z['response_m_s']:.4f} | {z['maintained']} | {z['joint']} |")
    for r in hold[k]:
        n=r['start'];tr=r['conditions']
        x=original[n];g=next((t for t in gain.get(k,{}).get('rows',[]) if t['start']==n),{})
        entry=dict(model=k,start=n,official_gait=x['gait'],official_kept=x['maintained'],official_mae=x['mae_m_s'],official_gap=x['response_m_s'],official_joint=x['joint'],official_slow=avg(u[n]['slow']) if n in u else None,official_fast=avg(u[n]['fast']) if n in u else None,held_trio_full=all(f['full'] for f in tr))
        for j,key in enumerate(['slow','neutral','fast']):
            for i in (2,4,6):
                entry[f'held_{key}_{i-2}_{i}']=avg(tr[j]['speeds'][i:i+2]) if len(tr[j]['speeds'])>=i+2 else None
        entry.update(probe_gain2_gait=g.get('gait'),probe_gain2_kept=g.get('maintained'),probe_gain2_gap=g.get('response_m_s'),probe_gain2_joint=g.get('joint'))
        fields.append(entry)
valid=[v for v in fields if v['official_gait'] and not v['model'].startswith('Flight')]
assert len(valid)==78 and sum(x['official_mae']<=.15 for x in valid)==77
assert all(x['official_kept'] and x['official_gap']<.15 for x in valid)
assert all(r['official_slow']>1.30 for r in valid if r['model'].startswith('Rapid'))
for t,better,n in [('Rapid',3,19),('Toe',20,20)]:
    l,r=signed[t+'-A'],signed[t+'-B']; keys=l.keys() & r.keys()
    assert len(keys)==n and sum(r[j]>l[j] for j in keys)==better
with (D/'ProbeTrials.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.DictWriter(f,fieldnames=list(fields[0]))
    writer.writeheader();writer.writerows(fields)
text=['# Why did two walkers miss the speed check?','',
'The main issue was insufficient speed separation. In the short-step and toe cases, 78 of 80 evaluation trials produced a valid walk. All 78 retained their own repair and 77 met the mean absolute speed error limit. None met the 0.15 m/s fast–slow threshold. Both short-step policies ended early on start 56010001.','',
'## Original Phase 5 results','',
'Speeds are in m/s. Each row uses 20 paired starts under one selected training seed. Speed means and maxima use valid walks. Commands were 1.10 and 1.50 m/s. A retained the speed-error cost and B multiplied it by 1.5. Flight-B is a passing reference with a different starting policy.','',
'| Model | Walk | Kept | Slow | Fast | Gap | Largest gap | Joint |','|---|---:|---:|---:|---:|---:|---:|---:|',*endpoints,'',
'Rapid-B showed a smaller gap than A on 16 of 19 matched valid walks. All 38 valid Rapid trials exceeded 1.30 m/s during the slow block. Toe-B improved on A in 20 of 20 matched trials. It slowed down in both blocks, with a larger slowdown during the slow command. These are within-policy comparisons. They do not establish reproducibility across training seeds.','',
'## Held commands with the policy frozen','',
'From the same initial state, each run used 1.30 m/s for 2 s. We checked that the state at the switch was identical, then compared three separate runs holding 1.10, 1.30 or 1.50 for 6 s. Gaps use fast minus slow for complete trios. These tests describe timing only. They do not change the 2 s scoring rule.','',
'| Model | Complete trios | Gap at 0–2 s | Gap at 2–4 s | Gap at 4–6 s |','|---|---:|---:|---:|---:|',*long,'',
'## Command sensitivity and fixed speed scaling','',
'For each archived valid walk we sampled the same physical state every five actions after 1 s, then changed only the command. Action RMS is the root mean square difference between the six clipped action outputs at 1.10 and 1.50. Playback reproduced the stored actions to within 0.000002. Action sensitivity is a diagnostic. It does not directly measure forward motion.','',
'| Model | States | Action RMS | Slow samples below 1.30 and above zero | Mean change in progress factor |','|---|---:|---:|---:|---:|',*action,'',
'Positive gait terms use a progress factor capped at a filtered velocity of 1.30 m/s. The last column recomputes that factor on the same slow-block trajectories with a 1.10 cap. This measures direct exposure to the proposed change. It cannot predict the effect of retraining. The original progress factor was already saturated for almost all slow samples in Rapid.','',
'## Input sensitivity probe only','',
'We doubled the normalized command feature’s deviation from its 1.30 reference during inference. The original command, physics, timeline and score were unchanged. We checked the first 250 actions against the archived run. The amplified feature lies outside the original training range. This diagnostic cannot qualify any arm for Phase 6.','',
'| Model | Original gap | Probe gap | Kept /20 | Joint /20 |','|---|---:|---:|---:|---:|',*doubled,'',
'## Next controlled tests, proposed only','',
'- Rapid 710002. Copy the A endpoint twice. Keep one copy unchanged. In the other, after the first 0.2 s of each slow block, subtract 0.5 times the positive excess of trailing 0.2 s speed above 1.10 m/s per action. Keep the fast and neutral rewards unchanged. The coefficient is an exploratory setting.',
'- Toe 840001. Copy the B endpoint twice. Keep the B tracking cost in both arms. Compare the original command input with a 2× deviation around 1.30 during both training and inference. Preserve the actual target and independent scorer. Test whether learning with that input improves valid speed separation.',
'- Use equal budgets of 2M additional steps per arm, unchanged PPO settings and the fixed training seed per direction. Pair simulator resets and 20 fresh evaluation starts within each case. Freeze the design before fitting. Require 16/20 trials with valid gait, no target recurrence, speed MAE ≤ 0.15 and gap ≥ 0.15. Report the other faults separately. Keep any future development variant separate from existing Phase 6 conditions.','',
'These diagnostics do not identify a unique cause. No weights were updated. [Per-trial diagnostics](ProbeTrials.csv) · [Original endpoint report](../Summary.md) · [Held-command records](HeldCommands.json) · [Same-state records](SameState.json) · [Gain probe](DiagnosticOnlyInputGain2.json)','']
(D/'Report.md').write_text('\n'.join(text),encoding='utf8')
print('\n'.join(endpoints+long+action+doubled))
