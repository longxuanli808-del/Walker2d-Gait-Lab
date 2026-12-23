"""Describe the available paired endpoints without pooling or reclassifying them."""
from pathlib import Path
from statistics import median
import csv,json
home=Path(__file__).resolve().parent
root=home.parents[2]/'outputs'/'Train5080'
target=root/'Phase4E'/'Rapid-Short-Steps.md'
def read(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def yes(r,k):
    assert r[k] in ('True','False')
    return r[k]=='True'
def med(rows,k,scale=1):
    v=[float(r[k])*scale for r in rows if r.get(k)]
    return ('%.2f'%median(v)) if v else '—'
def summary():
    disc=read(target.parent/'Calibration'/'Discovery-7302.csv')
    keep=[r for r in disc if yes(r,'gait')]
    assert len(disc)==20 and len(keep)==19 and all(yes(r,'fast_short') for r in keep)
    lines=['# Rapid short steps | Phase 4','',
       'The test asks whether changing the reward reduces rapid short steps while both policies still walk at comparable speeds. This study measures the initial repair. It does not test recurrence after another edit.','',
       '## Single-model discovery','',
       f'The archived 2M policy from exploration (seed 7302) walked on {len(keep)} of 20 fresh starts. All {len(keep)} walking trials showed the target fault. Median cadence was {med(keep,"step_hz")} steps/s and forward foot separation at touchdown was {med(keep,"placement_m",100)} cm. These are repeated tests of one model found retrospectively. It cannot be substituted for a failed R0 or paired with a different R1. [Discovery trials](Calibration/Discovery-7302.csv).',
       '','## Reading the results','',
       'R0 credits accepted alternate steps. R1 scales that credit by elapsed time and forward placement. Each pair starts with matched weights and a shared training seed. Each arm learns its own policy from scratch. The 20 resets are matched within a pair and disjoint across pairs. An incomplete or nonwalking trial stays in the walking denominator and has no target label.','',
       'Each arm must walk on at least 16/20 starts. At least 10 starts must be jointly walkable within 0.20 m/s. The same trial must exceed five verified alternating steps per second and have median forward placement under 30 cm to count as a fault. A passing comparison requires at least 30% faults in R0 and at most 10% in R1, a mean cadence drop of at least 0.5 steps/s, a mean placement gain of at least 5 cm and no newly introduced hard landings on matched starts. These limits are task-specific.','',
       'The 2M pilot and two 10M validations must each pass before independent motion review. A failed pilot stops both validations. A conditional 4M diagnostic uses a different seed and cannot replace any endpoint. Differences between the pilot and the diagnostic cannot be attributed solely to duration.',
       '','[Historical studies and unsuccessful attempts](Exploration/Inventory.md) · [Coordinate and contact audit](MotionAudit/Audit.md) · [Contact timing and exclusions](MotionAudit/Intervals.md)']
    for series,method in [('Phase4E','Standard PPO policy'),('Phase4E2','PPO policy with shared left and right parameters')]:
        d=root/series
        name='4E.2' if series.endswith('2') else '4E'
        rel='../'+series+'/' if name=='4E.2' else ''
        info=json.loads((d/'Protocol.json').read_bytes())
        lines+=['',f'## {name} · {method}','',info.get('method_change','Both arms use a standard multilayer perceptron.')+f' [Protocol]({rel}Protocol.json).','']
        if not (d/'Screen.json').exists():
            lines+=['No verified endpoint in this export yet.']
            continue
        rows=read(d/(series+'-Episodes.csv'))
        pairs=read(d/(series+'-Pairs.csv'))
        lock=json.loads((d/'Screen.json').read_bytes())
        lines+=['**'+lock['study']['cadence']+'** · '+f'[Report]({rel}{series}-Report.md) · [All trials]({rel}{series}-Episodes.csv) · [Reproducibility archive]({rel}{series}-Records.zip)','',
          '| Training seed | Role | Steps per arm | R0 walks | R1 walks | Matched | Matched fault counts R0 → R1 |','|---|---|---:|---:|---:|---:|---|']
        details=['','Walking is assessed before symptoms. Load share and unsupported time are medians across complete trials, including walking failures. Speed, cadence and placement are medians across qualifying walks only. A dash indicates an undefined measure.','',
          '| Seed | Arm | Complete | Weaker foot share | Unsupported | Walking speed (m/s) | Cadence (steps/s) | Placement (cm) | Faults / walks |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|']
        for pair in pairs:
            seed=pair['seed']
            n=int(pair['matched'])
            f=(pair['R0_events']+' → '+pair['R1_events']) if n else 'Unassessable'
            tag='[{}]({}Review/{}/review.html)'.format(seed,rel,seed) if (d/'Review'/seed/'review.html').is_file() else seed
            role='Diagnostic only' if pair['stage']=='extension' else pair['stage'].title()
            lines.append(f"| {tag} | {role} | {int(pair['training_steps'])//1000000}M | {pair['walks_R0']}/20 | {pair['walks_R1']}/20 | {n} | {f} |")
            for a in ['R0','R1']:
                arm=[r for r in rows if r['arm']==a and r['seed']==seed]
                full=[r for r in arm if yes(r,'full')]
                ok=[r for r in arm if yes(r,'gait')]
                assert len(arm)==20 and len(ok)==int(pair['walks_'+a])
                events=str(sum(yes(r,'fast_short') for r in ok))+'/'+str(len(ok)) if ok else '—'
                vals=[seed,a,str(len(full)),*[med(full,k,100)+'%' if full else '—' for k in ('minor','unloaded')],med(ok,'post_speed'),med(ok,'step_hz'),med(ok,'placement_m',100),events]
                details.append('| '+' | '.join(vals)+' |')
        lines+=details
    lines+=['','## Interpretation limits','',
    'Failure to produce a walking R0 with the target fault leaves the repair effect unresolved. Rapid hopping on one side is a different failure. No pair is promoted solely on the basis of one good R1. Keep these development attempts separate and report all of them. The anonymous replays support independent review. Creating them does not complete that review.','']
    return '\n'.join(lines)
if __name__=='__main__':
    body=summary()
    tmp=target.with_suffix('.md.tmp')
    tmp.write_text(body,encoding='utf8')
    tmp.replace(target)
    print(target)

