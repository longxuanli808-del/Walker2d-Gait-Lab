from pathlib import Path
import json
import urllib.request
dest=Path('../../../outputs/Train5080/Phase4E11')
d=json.loads((dest/'Reward-Audit.json').read_bytes())
source=json.loads((dest/'Protocol.json').read_bytes())
ids=['H2','H10','U10','B6']
labels=['H +2M','H +10M','U +10M','B 6M']
lines=['# Why the heel term can improve before the foot comes down','',
       'Walker2d-v5 · Phase 4E.11 · Historical action replay under the previous H reward','',
       'At +10M the continuous heel term paid **1.220 points per control tick** on average, up from 0.474 at +2M. The two-sample 2 cm bonus never activated on either H replay. A higher return under H can therefore coexist with persistent toe support. The joint analysis identifies the high torso position as a geometric limit in those walks.','',
       '## How the replay was verified','',
       'For each stored development trial passing the walking screen, the audit reset the stock environment to its original start and applied its recorded actions. Every simulated position matched the archived float32 positions over all 1,000 control ticks. The statistics use the final 875 ticks (7 s). The code checks the sum of the signed components for every scored tick. The 4E.10 data use starts 481000–481019 and the B reference uses 460000–460019. Subsets that pass walking differ across policies.','',
       '## Contributions per tick before reward normalization','',
       '| Component | '+' | '.join(labels)+' |','|---|---:|---:|---:|---:|']
for title,field in [('Stock reward less forward velocity','native'),('Speed tracking','tracking'),('Torso angle cost','upright'),('Instability cost','instability'),('Alternating stride credit','alternation'),('Air time cost','airborne'),('Other motion terms, net','other_motion'),('Core subtotal','core'),('Loaded heel credit','heel'),('Total under H','total')]:
    lines.append('| '+title+' | '+' | '.join(f"{d[k]['means'][field]:.4f}" for k in ids)+' |')
lines.extend(['', 'Other motion terms include single support, swing progress, slip, delayed alternation, double support and imbalance. The stock component includes control cost. Each replay uses the same H formula. U and B values are counterfactual scores on earlier policies. Their training rewards differed.','',
       '## When the 2 cm bonus fired','',
       '| Model | Walks | Control ticks | Loaded foot samples | At most 2 cm | Two consecutive low samples | Paid bonus | Age taper at zero |','|---|---:|---:|---:|---:|---:|---:|---:|'])
for label,k in zip(labels,ids):
    c=d[k]['counts']
    lines.append('| '+label+' | '+str(len(d[k]['starts']))+'/20 | '+' | '.join(f"{c[f]:,}" for f in ['ticks','loaded','below2','sustained','bonus','zero_weight'])+' |')
lines.extend(['','H reads the contact solution from the last physics substep. Each loaded foot must support at least 5% of body weight. Bonus counts are sample pairs ending at that tick with positive progress and age weight. The H age taper is zero from the 28th consecutive loaded tick onward. A tick can have two loaded feet. The assessment instead samples the first substep and scores complete stances. These denominators are different.','',
       '## What this supports','',
       'The prior H gradient rewards modest heel lowering even when the final bonus stays out of reach. The earlier B walker supplies a useful feasibility check because the H bonus does activate on its recorded movements. B also receives less alternating stride credit and more posture cost under the same formula. These patterns suggest a possible trade-off, but comparing different policies and starts cannot identify a causal conflict.','',
       'The replay measures deterministic evaluation trajectories. Exploratory actions, early falls and transient postures can generate low samples during optimization. The new run logs those events separately. Training counts alone cannot certify normal walking or a repair.','',
       '[Joint geometry](Joint-Diagnosis.md) · [Recorded component totals and input hashes](Reward-Audit.json) · [Comparison design](Design.md)',''])
(dest/'Reward-Diagnosis.md').write_text('\n'.join(lines))
with urllib.request.urlopen('http://127.0.0.1:8780/status.json',timeout=4) as conn:data=json.load(conn)
jobs=data['pairs'][0]['jobs']
for key in ('common_rollout','initial'):
    assert len(set(r[key] for r in jobs))==1
assert jobs[0]['first_rollout']!=jobs[1]['first_rollout']
assert data['results']['history'][0]['R0']==json.loads(Path('../p4e10/archive/results/p4e10/results.json').read_bytes())['history'][-1]['R1']
p=source['checkpoint']
(dest/'Design.md').write_text(f"""# Walker2d · A controlled test of staged heel lowering

Phase 4E.11 · H versus V3 · One training seed (47401)

**Question.** Does a staged target for the torso and heel improve loaded foot posture beyond an equal continuation of H while retaining walking and avoiding rapid short steps?

## Starting point

Both branches resume the **same** +10M H model from Phase 4E.10. The +10M counter starts at the C policy selected at 8M. Each branch adds 8M transitions. The displayed endpoint is +18M after C. The torso root height must reach 1.23 m or lower for the foot geometry to permit 2 cm heel clearance. The observed H starting policy stayed above that height in all previously held-out passing walks. The preceding action replay also found no 2 cm bonuses in the deterministic H development walks.

## Reward comparison

| Added training in this run | Displayed count | H control | V3 heel target | V3 torso ceiling |
|---|---|---|---:|---:|
| 0 to 2M | +10M to +12M | Unchanged H | 11 cm | 127.5 cm |
| 2M to 4M | +12M to +14M | Unchanged H | 8 cm | 124.5 cm |
| 4M to 6M | +14M to +16M | Unchanged H | 5 cm | 121.5 cm |
| 6M to 8M | +16M to +18M | Unchanged H | 2 cm | 118.5 cm |

These are soft training targets. V3 combines smooth credit for lowering the heel and torso with credit for keeping the heel low for two loaded samples. The original 2 cm bonus condition remains present throughout. V3 also extends the duration of stance credit to reduce incentives for interrupting support. These changes are assessed together. The experiment cannot assign the result to one component. No external force, action correction or motion clip controls either policy.

The arm identifiers are heel0 (H, current reward) and heel1 (V3, staged reward). The last sentence about U and H in the inherited criteria block in Protocol.json uses historical arm names. It means control and intervention, respectively. The frozen intervention field, code and filenames define the actual arms.

## Controls and checks

Both branches retain the saved policy, value network, optimizer and observation and return statistics. Both start new episodes with matched random seeds. Saved checkpoints omit in-flight physics and RNG states. CPU PPO, 128 environments per arm, four workers, 50 ticks per rollout (25 at each 2M boundary), batch size 256, ten epochs and fixed learning rate 0.000075 are shared. The curriculum clock counts every tick across episode resets.

- Restored model SHA-256 `{p['model']}`
- Restored normalization SHA-256 `{p['norm']}`
- Initial parameter digest, shared by both branches `{jobs[0]['initial']}`
- First 6,400 transitions, joint digest of observations, actions, episode starts and value predictions `{jobs[0]['common_rollout']}`. Both digests matched and the corresponding reward-inclusive digests differed.
- Replayed 2,000 actions on two historical trajectories before launching. The H reward was numerically identical to the original at every step. Poses remained unchanged across H and V3. Rechecked the source counts on 20 development starts against the archived H endpoint.

## Evaluation

The sole primary endpoint is +18M on new starts 530000–530019. A development series on 481000–481019 is descriptive. The preview starts at 483000. All trial failures remain in the walking denominator. A failed walk cannot resolve a symptom.

The fixed gait screen requires an eight-second walk and all eleven checks. A complete stance counts as lowered when two consecutive loaded samples are at or below 2 cm. A walk is affected if either foot misses lowering in at least 80% of its eligible stances. At least three complete usable stances per foot are required. The foot load is a proxy and cannot establish pressure at the heel.

The source and the candidate must each produce at least 16 passing walks. At least ten pairs must pass from the same start within 0.20 m/s. At least 30% of matches must be affected initially and at most 10% after training, with no new hard landings. Compare H and V3 directly to assess the effect of the new reward beyond extra training. Rapid short steps require both more than five steps per second and median forward placement below 30 cm. Report their return among initially clear matches and separately among corrected matches. A single training seed cannot demonstrate reproducibility across seeds.

[Joint diagnosis](Joint-Diagnosis.md) · [Reward diagnosis](Reward-Diagnosis.md) · [Locked formula and thresholds](Protocol.json)
""")
