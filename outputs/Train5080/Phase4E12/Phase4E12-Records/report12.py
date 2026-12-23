"""Rebuild the 4E.12 English report using only archived scores and Python's standard library."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
from statistics import mean, median

RESUME = 18_000_000
END = 26_000_000
DEVELOPMENT = tuple(range(RESUME, END + 1, 2_000_000))
SPLITS = {'held': (540000, (RESUME, END)), 'development': (481000, DEVELOPMENT)}
N_SETS = sum(2 * len(steps) - 1 for _, steps in SPLITS.values())
MEASURES = ('heel_cm', 'pitch_deg', 'no_lower', 'no_lower_l', 'no_lower_r', 'post_speed', 'step_hz', 'placement_m', 'landing_bw', 'unloaded')
CHECKS = ('pace', 'upright', 'ground', 'balanced', 'alternating', 'low_slip',
          'drag_ok', 'period_ok', 'lead_ok', 'symmetry_ok', 'clearance_ok')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write(path, text):
    tmp = path.with_suffix(path.suffix + '.part')
    tmp.write_bytes(text.encode('utf-8'))
    tmp.replace(path)


def export(dest, name, rows, default):
    buf = io.StringIO(newline='')
    fields = list(dict.fromkeys(k for row in rows for k in row)) or default
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    write(dest / f'Phase4E12-{name}.csv', buf.getvalue())


def variants(step):
    return ('Source',) if step==RESUME else ('H','V4')


def trials(folder, split, arm, step):
    require(arm in variants(step) and step in SPLITS[split][1], 'Invalid arm or checkpoint')
    tag = f's47401-heel{int(arm=="V4")}-{step}S' + ('-hold' if split == 'held' else '')
    path = folder / 'diagnostics' / (tag + '.scores.json')
    if not path.is_file():
        return None
    data = json.loads(path.read_bytes())
    require(data.get('label',tag)==tag, f'Incorrect label in {tag}')
    rows = sorted(data['episodes'], key=lambda r:r['start'])
    first = SPLITS[split][0]
    require([r['start'] for r in rows]==list(range(first,first+20)), f'Unexpected starts for {tag}')
    require(len({r['initial_hash'] for r in rows})==20, f'Duplicate initial states in {tag}')
    for r in rows:
        require(r['gait']==(r['symptom'] is not None), f'Invalid denominator in {tag}')
        if not r['gait']:
            continue
        require(r['full'] and r['eligible'] and all(r[k] for k in CHECKS), f'Invalid walking label in {tag}')
        require(all(math.isfinite(r[k]) for k in MEASURES), f'Missing walking measurements in {tag}')
        for side in ('r','l'):
            n = r['stances_'+side]
            require(n>=3 and r['no_lower_'+side]==r['missed_lower_'+side]/n, f'Stance mismatch in {tag}')
        require(r['no_lower']==max(r['no_lower_l'],r['no_lower_r']), f'Inconsistent stance counts in {tag}')
        require(0<=r['no_lower_3cm']<=r['no_lower']<=r['no_lower_1cm']<=1, f'Invalid sensitivity in {tag}')
        require(0<=r['no_lower']<=1 and r['symptom']==(r['no_lower']>=.80), f'Toe label mismatch in {tag}')
        require(r['fast_short']==(r['step_hz']>5 and r['placement_m']<.30), f'Step label mismatch in {tag}')
        require(r['hard_landing']==(r['landing_bw']>4), f'Landing label mismatch in {tag}')
    return rows


def describe(split, arm, step, rows):
    good = [r for r in rows if r['gait']]
    n = len(good)
    full = sum(r['full'] for r in rows)
    return dict(split=split, arm=arm, added_steps=step, total=len(rows), full=full, early=len(rows)-full,
                ended_by_2s=sum((not r['full']) and r['seconds']<=2 for r in rows),
                time_range_early_s='–'.join(f'{fn(r["seconds"] for r in rows if not r["full"]):.3f}'
                                            for fn in (min,max)) if full<len(rows) else None,
                lowered=sum(r['stances_'+side]-r['missed_lower_'+side] for r in good for side in ('l','r')),
                stances=sum(r['stances_'+side] for r in good for side in ('l','r')),
                walking=n, other_failures=full-n, unscored=len(rows)-n, median_duration_s=median(r['seconds'] for r in rows),
                toe_n=sum(r['symptom'] for r in good) if n else None,
                toe_1cm_n=sum(r['no_lower_1cm']>=.80 for r in good) if n else None,
                toe_3cm_n=sum(r['no_lower_3cm']>=.80 for r in good) if n else None,
                fast_n=sum(r['fast_short'] for r in good) if n else None,
                hard_n=sum(r['hard_landing'] for r in good) if n else None,
                walks_without_either=sum(not r['symptom'] and not r['fast_short'] for r in good),
                **{k:mean(r[k] for r in good) if n else None for k in MEASURES})


def matched(*rows):
    speeds = [r['post_speed'] for r in rows if r['gait']]
    return len(speeds)==len(rows) and max(speeds)-min(speeds)<=.20


def pairs(split, arm, step, source, rows, left='Source', left_steps=RESUME):
    """Match the source with one branch or compare both branches at equal budgets."""
    longitudinal = left == 'Source'
    require(step>RESUME and arm in variants(step) and
            ((longitudinal and left_steps==RESUME) or
            (left=='H' and arm=='V4' and left_steps==step)), 'Invalid comparison')
    require(len(source)==len(rows)==20 and
            all((a['start'],a['initial_hash'])==(b['start'],b['initial_hash']) for a,b in zip(source,rows)),
            'Mismatched comparison starts')
    selected = [(a,b) for a,b in zip(source,rows) if matched(a,b)]
    clean = [(a,b) for a,b in selected if longitudinal and not a['fast_short']]
    repaired = [(a,b) for a,b in clean if a['symptom'] and not b['symptom']]
    n = len(selected)
    result = dict(split=split, left=left, left_steps=left_steps, arm=arm, added_steps=step,
                  source_walks=sum(a['gait'] for a in source), walks=sum(b['gait'] for b in rows),
                  both_walk=sum(a['gait'] and b['gait'] for a,b in zip(source,rows)),
                  walk_gain=sum(not a['gait'] and b['gait'] for a,b in zip(source,rows)),
                  walk_loss=sum(a['gait'] and not b['gait'] for a,b in zip(source,rows)),
                  neither_walk=sum(not a['gait'] and not b['gait'] for a,b in zip(source,rows)),
                  matches=n, source_toe=sum(a['symptom'] for a,b in selected) if n else None,
                  post_toe=sum(b['symptom'] for a,b in selected) if n else None,
                  toe_resolution=sum(a['symptom'] and not b['symptom'] for a,b in selected) if n else None,
                  toe_new=sum(not a['symptom'] and b['symptom'] for a,b in selected) if n else None,
                  left_fast=sum(a['fast_short'] for a,b in selected) if n else None,
                  right_fast=sum(b['fast_short'] for a,b in selected) if n else None,
                  fast_eligible=len(clean) if longitudinal else None,
                  fast_return=sum(b['fast_short'] for a,b in clean) if clean else None,
                  toe_cleared_fast_eligible=len(repaired) if longitudinal else None,
                  fast_return_after_toe_clear=sum(b['fast_short'] for a,b in repaired) if repaired else None,
                  new_hard=sum(not a['hard_landing'] and b['hard_landing'] for a,b in selected) if n else None,
                  **{'delta_'+k:mean(b[k]-a[k] for a,b in selected) if n else None for k in MEASURES},
                  matched_starts=' '.join(str(a['start']) for a,b in selected),
                  toe_cleared_starts=' '.join(str(a['start']) for a,b in repaired) if longitudinal else None,
                  fast_after_toe_starts=' '.join(str(a['start']) for a,b in repaired if b['fast_short']) if longitudinal else None,
                  fast_return_starts=' '.join(str(a['start']) for a,b in clean if b['fast_short']))
    if left == 'Source':
        gates = {'fewer than 16 source walks': result['source_walks'] >= 16,
                 'fewer than 16 branch walks': result['walks'] >= 16, 'fewer than 10 matches': n >= 10,
                 'initial toe-support rate below 30%': n > 0 and 10*result['source_toe'] >= 3*n,
                 'toe-support rate above the 10% limit': n > 0 and 10*result['post_toe'] <= n,
                 'new hard landings': n > 0 and result['new_hard'] == 0}
        result.update(screen_pass=all(gates.values()) if n else None,
                      decision='Unassessable' if not n else 'Met numerical screen only' if all(gates.values()) else
                      'Failed (' + ', '.join(k for k,v in gates.items() if not v) + ')')
    return result


def ratio(value, total):
    return f'{value}/{total}' if total and value is not None else '—'


def fmt(value, scale=1):
    return '—' if value is None else f'{value*scale:.2f}'


def keyline(d):
    return f"| {d['arm']} | +{d['added_steps']:,} |"


def triples(split, step, source, control, repair):
    """All three policies must walk and all three speeds must lie within 0.20 m/s."""
    require(len(source)==len(control)==len(repair)==20, 'Incomplete three-way comparison')
    trials = list(zip(source,control,repair))
    require(all(len({(r['start'],r['initial_hash']) for r in t})==1 for t in trials),
            'Three-way comparison starts differ')
    joint = [t for t in trials if matched(*t)]
    clean = [t for t in joint if not t[0]['fast_short']]
    n = len(joint)
    out = dict(split=split, added_steps=step, matches=n,
               starts=' '.join(str(t[0]['start']) for t in joint),
               fast_eligible=len(clean))
    for i,arm in enumerate(('source','H','V4')):
        out[arm+'_toe'] = sum(t[i]['symptom'] for t in joint) if n else None
        out[arm+'_fast'] = sum(t[i]['fast_short'] for t in joint) if n else None
        for k in MEASURES:
            out[arm+'_'+k] = mean(t[i][k] for t in joint) if n else None
        if i:
            corrected = [t for t in clean if t[0]['symptom'] and not t[i]['symptom']]
            out[arm+'_fast_return'] = sum(t[i]['fast_short'] for t in clean) if clean else None
            out[arm+'_corrected_eligible'] = len(corrected)
            out[arm+'_return_after_correction'] = (sum(t[i]['fast_short'] for t in corrected)
                                                   if corrected else None)
            out[arm+'_new_hard'] = sum(t[i]['hard_landing'] and not t[0]['hard_landing']
                                       for t in joint) if n else None
    return out


def endpoint(lines, pairs, triples):
    held = {p['left']+'-'+p['arm']:p for p in pairs if p['split']=='held' and p['added_steps']==END}
    if 'Source-V4' not in held:
        lines.extend(['Awaiting the final comparison.', ''])
        return
    p = held['Source-V4']
    lines.extend([f"**V4 screen at +26M** · {p['decision']}. "
                  f"V4 passed walking checks on {p['walks']}/20 starts. "
                  f"The source passed on {p['source_walks']}/20.", ''])
    if p['source_walks']<16:
        lines.extend(['The starting policy also missed the 16-walk minimum on the held-out starts. '
                      'A lower heel or improved walking rate cannot qualify this comparison as a repair.', ''])
    n = p['matches']
    if n:
        lines.extend([f"On {n} speed-matched walks, persistent toe support changed from {p['source_toe']}/{n} "
                      f"to {p['post_toe']}/{n}. It resolved on {p['toe_resolution']} starts "
                      f"and appeared on {p['toe_new']} previously unaffected starts. "
                      f"Mean heel clearance changed by {p['delta_heel_cm']:+.2f} cm.", ''])
    else:
        lines.extend(['No starts qualified for a speed-matched assessment of the source and V4.', ''])
    if p['fast_eligible']:
        lines.extend([f"Rapid short steps returned in {p['fast_return']}/{p['fast_eligible']} "
                      "matched walks initially free of rapid short steps.", ''])
    else:
        lines.extend(['No matched source walks qualified for the rapid-step recurrence analysis.', ''])
    if p['toe_cleared_fast_eligible']:
        lines.extend([f"Among matched walks with toe correction and no rapid short steps at the source, "
                      f"rapid short steps returned in {p['fast_return_after_toe_clear']}/{p['toe_cleared_fast_eligible']}.", ''])
    else:
        lines.extend(['No matched walk met both conditions of toe correction and absence of rapid short steps at the source. Recurrence after correction cannot be assessed.', ''])
    if 'Source-H' in held:
        h = held['Source-H']
        lines.extend([f"**H control at +26M** · {h['decision']}. H passed walking checks on {h['walks']}/20 starts.", ''])
    if 'H-V4' in held:
        d=held['H-V4']
        if d['matches']:
            n=d['matches']
            lines.extend([f"Of {n} walks matched directly between H and V4 at +26M, {d['source_toe']} in H "
                          f"and {d['post_toe']} in V4 showed persistent toe support. Rapid short steps occurred in "
                          f"{d['left_fast']} in H and {d['right_fast']} in V4. Mean heel clearance was "
                          f"{d['delta_heel_cm']:+.2f} cm in V4 relative to H.", ''])
        else:
            lines.extend(['No walks qualified for a direct comparison of H and V4.', ''])
    lines.extend(['## Walking changes on all 20 starts','',
                  '| Comparison | Both walked | Only second walked | Only first walked | Neither walked |',
                  '|---|---:|---:|---:|---:|'])
    for d in held.values():
        lines.append(f"| {d['left']} vs {d['arm']} | {d['both_walk']} | {d['walk_gain']} | "
                     f"{d['walk_loss']} | {d['neither_walk']} |")
    lines.extend(['', 'Each comparison includes all starts, regardless of speed. The H vs V4 row compares two alternative rewards from the same V3 source.', ''])
    t = next((r for r in triples if r['split']=='held' and r['added_steps']==END),None)
    if not t:
        return
    n=t['matches']
    lines.extend(['## Same starts across all three policies', '',
                  f"{n}/20 held-out starts passed all three walking screens with a speed range of at most 0.20 m/s. "
                  "Each row below uses this one shared subset.", ''])
    if n:
        lines.extend(['| Policy | Persistent toe support | Heel (cm) | Rapid steps | Rapid returns | Returns after toe correction | New hard landings |',
                      '|---|---:|---:|---:|---:|---:|---:|'])
        for arm in ['source','H','V4']:
            fields = [ratio(t[arm+'_toe'],n),fmt(t[arm+'_heel_cm']),ratio(t[arm+'_fast'],n)]
            fields.extend(['—']*3 if arm=='source' else [
                ratio(t[arm+'_fast_return'],t['fast_eligible']),
                ratio(t[arm+'_return_after_correction'],t[arm+'_corrected_eligible']),
                ratio(t[arm+'_new_hard'],n)])
            lines.append('| '+('Source' if arm=='source' else arm)+' | '+' | '.join(fields)+' |')
        lines.append('')


def section(lines, records, contrasts):
    if not records:
        lines.extend(['Awaiting evaluation.', ''])
        return
    lines.extend(['| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Lowered / stances | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in records:
        n = r['walking']
        lines.append(f"{keyline(r)} {r['full']}/20 | {n}/20 | {ratio(r['toe_n'],n)} | "
                     f"{ratio(r['lowered'],r['stances'])} | {ratio(r['toe_1cm_n'],n)} | {ratio(r['toe_3cm_n'],n)} | "
                     f"{ratio(r['fast_n'],n)} | {r['walks_without_either']}/20 |")
    lines.extend(['', 'Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps. Lowered stances use the 2 cm threshold. The count pools both feet across passing walks.', '',
                  '| Fit | Added steps | Heel (cm) | Pitch (°) | No lowering L (%) | No lowering R (%) | Speed (m/s) | Steps/s | Lead (cm) |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in records:
        fields = [('heel_cm',1), ('pitch_deg',1), ('no_lower_l',100), ('no_lower_r',100),
                  ('post_speed',1), ('step_hz',1), ('placement_m',100)]
        lines.append(f"{keyline(r)} " + ' | '.join(fmt(r[k], scale) for k,scale in fields) + ' |')
    lines.append('')
    contrasts = [p for p in contrasts if p['left']=='Source']
    if not contrasts:
        return
    lines.extend(['| Source vs | Added steps | Matched | Toe before | Toe after | Rapid returns | Returns after toe correction | New hard landings | Toe screen |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---|'])
    for p in contrasts:
        n = p['matches']
        lines.append(f"{keyline(p)} {n} | {ratio(p['source_toe'],n)} | {ratio(p['post_toe'],n)} | "
                     f"{ratio(p['fast_return'],p['fast_eligible'])} | "
                     f"{ratio(p['fast_return_after_toe_clear'],p['toe_cleared_fast_eligible'])} | "
                     f"{ratio(p['new_hard'],n)} | {p['decision']} |")
    lines.append('')


def training(folder):
    """Aggregate phase metrics by step count. A loaded tick can be the second half of a pair."""
    summaries=[]
    for arm, suffix in [('H','0'),('V4','1')]:
        records = (folder/('heel'+suffix+'-47401')/'metrics.jsonl').read_bytes().splitlines()
        rows=[json.loads(entry) for entry in records]
        require(len(rows)==1253 and rows[0]['steps']==RESUME and rows[-1]['steps']==END,
                'Unexpected training budget for '+arm)
        for phase in range(1,5):
            block=rows[(phase-1)*313:phase*313+1]
            start, end=DEVELOPMENT[phase-1:phase+1]
            require(block[0]['steps']==start and block[-1]['steps']==end,
                    'Wrong block boundaries for '+arm)
            weighted=[]
            for prev,r in zip(block,block[1:]):
                size=r['steps']-prev['steps']
                require(r['phase_index']==phase and size in (3200,6400) and
                        0<=r['two_cm_count']<=r['stage_count']<=r['load_count']<=2*size,
                        'Inconsistent foot counts for '+arm)
                require(r['stage_count']==r['two_cm_count'], '2 cm counts should agree throughout')
                require(all(math.isfinite(r[k]) for k in ['root_z','heel_reward','reward','startup_adjustment','posture_credit']),
                        'Invalid reward or root telemetry')
                if arm=='V4':
                    require(0<=r['posture_credit']<=min(1.45,r['heel_reward'])+1e-6 and r['heel_reward']<=6+1e-6,
                            'Unexpected foot posture reward')
                else:
                    require(r['startup_adjustment']==r['posture_credit']==0, 'Control has active V4 terms')
                weighted.append((size,r))
            def average(name):
                return math.fsum(size*r[name] for size,r in weighted)/(end-start)
            def count(name):
                return sum(r[name] for size,r in weighted)
            loaded=count('load_count')
            threshold_count=count('stage_count')
            low=count('two_cm_count')
            summary=dict(arm=arm,phase=phase,start_steps=start,end_steps=end,transitions=end-start,
                         heel_threshold_cm=2,root_ceiling_m=1.185 if arm=='V4' else None,
                         loaded_foot_ticks=loaded,stage_hits=threshold_count,two_cm_hits=low,
                         stage_fraction=threshold_count/loaded if loaded else None,
                         two_cm_fraction=low/loaded if loaded else None,
                         mean_root_z_m=average('root_z'),mean_heel_reward=average('heel_reward'),
                         mean_startup_adjustment=average('startup_adjustment'),mean_posture_credit=average('posture_credit'),
                         mean_total_reward=average('reward'),
                         mean_other_reward=average('reward')-average('heel_reward')-average('startup_adjustment'),
                         episodes=block[-1]['episodes']-block[0]['episodes'],
                         falls=block[-1]['falls']-block[0]['falls'])
            summaries.append(summary)
    return sorted(summaries,key=lambda r:(r['phase'],r['arm']))


def training_table(lines, records):
    lines.extend(['## Training signals', '',
                  'The two arms started with the same policy and the same first rollout observations, '
                  'actions, episode starts and value predictions. The full first rollout hashes differed '
                  'when rewards, returns and advantages were included.', '',
                  'Each row covers a block of two million additional steps. Both arms tracked the same 2 cm threshold throughout. '
                  'Early endings count training episodes that terminated before the time limit.', '',
                  '| Arm | Block end | Episodes | Early endings | Torso height (m) | Start term | Foot reward | Joint share | At 2 cm / loaded ticks | 2 cm (%) |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in records:
        n=r['loaded_foot_ticks']
        lines.append(f"| {r['arm']} | +{r['end_steps']//1_000_000}M | {r['episodes']} | {r['falls']} | "
                     f"{r['mean_root_z_m']:.3f} | {r['mean_startup_adjustment']:.4f} | "
                     f"{r['mean_heel_reward']:.3f} | {r['mean_posture_credit']:.3f} | "
                     f"{ratio(r['two_cm_hits'],n)} | {fmt(r['two_cm_fraction'],100)} |")
    lines.extend(['', 'Each tick measures one loaded foot at the last physics substep of a control step. '
                  'A hit requires that foot to be loaded on both the current and previous ticks with heel clearance at or below the threshold on both. '
                  'Both feet can count on the same step. Hits include overlapping pairs, falls and other training episodes. '
                  'These counts cannot establish stance-level success or how many walks passed.', '',
                  'The start term rewards early foot separation and penalizes instability during the first two seconds. '
                  'The joint share is the component of the foot reward that encourages level feet and moderate knee flexion. '
                  'It is already included in the foot reward. All rewards in this table are mean points per transition, '
                  'including zero values when the term is inactive. Heights and rewards weight every transition equally. '
                  'The reward formulas differ across branches. Reward magnitudes alone cannot establish better walking. '
                  '[Training table](Phase4E12-Training.csv)', ''])


def build(folder, dest):
    folder, dest = Path(folder), Path(dest)
    q = folder/'queue.json'
    status = json.loads(q.read_bytes()).get('status','waiting') if q.is_file() else 'waiting'
    dataset, summary, comparisons, episodes = {}, [], [], []
    states = {}
    joint = []
    for split, (_,steps) in SPLITS.items():
        for step in steps:
            for arm in variants(step):
                rows = trials(folder,split,arm,step)
                if not rows:
                    continue
                key = split,step,arm
                dataset[key] = rows
                hashes = [r['initial_hash'] for r in rows]
                require(states.setdefault(split,hashes)==hashes, f'Initial state mismatch for {key}')
                summary.append(describe(split,arm,step,rows))
                for r in rows:
                    clean = r.copy()
                    if not clean['gait']:
                        for field in ('symptom','persistent_toe','fast_short','hard_landing'):
                            clean[field] = None
                    episodes.append(dict(split=split,arm=arm,added_steps=step,**clean))
                if step!=RESUME:
                    src = dataset.get((split,RESUME,'Source'))
                    if src:
                        comparisons.append(pairs(split,arm,step,src,rows))
                    control = dataset.get((split,step,'H'))
                    if arm=='V4' and control:
                        comparisons.append(pairs(split,arm,step,control,rows,left='H',left_steps=step))
                        if src:
                            joint.append(triples(split,step,src,control,rows))
    require(set(states.get('held',[])).isdisjoint(states.get('development',[])), 'Initial states overlap')
    if status=='done':
        require(len(dataset)==N_SETS and len(episodes)==20*N_SETS, 'Completed run has missing trials')
        require(len(comparisons)==15 and len(joint)==5, 'Completed run lacks comparisons')
    lines = ['# Walker2d | Walking stability and heel lowering', '',
             f'Phase 4E.12 · {status} · {len(dataset)}/{N_SETS} evaluation sets available · training seed 47401', '',
             'Both branches started from the V3 policy saved at +18 million steps in Phase 4E.11. Each trained for eight million additional steps. Counts start at the C policy selected at 8 million steps in Phase 4E.7.', '',
             'The H control switched back to the earlier H reward using V3 weights. V4 adjusted the V3 reward for stability during the first steps and for knee and ankle posture. Both kept the same walking and rapid-step checks. These comparisons assess the combined changes. They cannot isolate individual reward terms or compare with an unchanged V3 continuation.', '',
             '## Held-out comparison at +26M', '']
    source=next((s for s in summary if s['split']=='development' and s['arm']=='Source'),None)
    if source:
        lines.extend([f"**Exploratory continuation.** V3 passed {source['walking']}/20 development starts at +18M. "
                      + ("This falls below the original 16-walk minimum. " if source['walking']<16 else "")
                      + "Even if a branch meets every numerical threshold on the held-out starts, this run cannot establish a validated repair case.", ''])
    endpoint(lines, comparisons, joint)
    for split in SPLITS:
        if split=='development':
            lines.extend(['## Development checkpoints', '', 'These checkpoints describe the training trajectory. The held-out endpoint compares the +18M source with the +26M policies on fresh starts.', ''])
        else:
            lines.extend(['## Held-out results by budget', ''])
        section(lines, [s for s in summary if s['split']==split], [p for p in comparisons if p['split']==split])
    checks=[]
    for (split, step, arm),rows in dataset.items():
        checks.append(dict(split=split,arm=arm,added_steps=step,full=sum(r['full'] for r in rows),
              early=sum(not r['full'] for r in rows),eligible=sum(bool(r.get('eligible')) for r in rows),
              **{k:sum(bool(r.get(k)) for r in rows) for k in CHECKS},walking=sum(r['gait'] for r in rows)))
    dest.mkdir(exist_ok=True,parents=True)
    export(dest,'Checks',checks,['split','arm','added_steps','walking'])
    if any(r['split']=='held' for r in summary):
        lines.extend(['## Why walks were excluded', '',
         '| Held-out fit | Added steps | Ended by 2 s | Ended later before timeout | Early ending range (s) | Completed but failed checks | Passed |',
         '|---|---:|---:|---:|---:|---:|---:|'])
        for s in summary:
            if s['split']=='held':
                lines.append(f"{keyline(s)} {s['ended_by_2s']} | {s['early']-s['ended_by_2s']} | "
                             f"{s['time_range_early_s'] or '—'} | {s['other_failures']} | {s['walking']} |")
        lines.extend(['', 'The 2 s split describes the first steps. It has no effect on the walking decision. '
                      'Early terminations do not count as corrected walks. The [walk check counts](Phase4E12-Checks.csv) include all 20 starts per row. A trial can miss more than one check.', ''])
    if status=='done':
        signals=training(folder)
        training_table(lines,signals)
        export(dest,'Training',signals,['arm','phase','transitions'])
    lines.extend(['## Reading the comparisons', '',
        '- Both branches reload the same Phase 4E.11 V3 policy, Adam state and normalization statistics. Both reset the environments and random streams. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075. H controls for the extra training at the same learning rate.',
        '- Development starts 481000–481019 are shared with Phase 4E.11. Fresh held-out starts 540000–540019 are common to the +18M source and both +26M policies. These trials test variation in initial conditions with one training seed. Generalization across training seeds remains untested.',
        '- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.',
        '- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.',
        '- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.',
        '- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires at least 16 walks per fit, at least 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.',
        '- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.',
        '- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.',
        '- In the pairs file, left and left_steps identify the earlier model or the H comparator. The arm and added_steps columns identify the right model. Source columns refer to the left model and changes are right minus left. The H to V4 comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.',
        '', '[Summary](Phase4E12-Summary.csv) · [Matched comparisons](Phase4E12-Pairs.csv) · [Three-way comparisons](Phase4E12-Triples.csv) · [Episodes](Phase4E12-Episodes.csv)', ''])
    dest.mkdir(exist_ok=True,parents=True)
    export(dest,'Summary',summary,['split','arm','added_steps','walking','toe_n','fast_n'])
    export(dest,'Pairs',comparisons,['split','left','left_steps','arm','added_steps','matches','source_toe','post_toe','fast_return','fast_eligible'])
    export(dest,'Triples',joint,['split','added_steps','matches'])
    export(dest,'Episodes',episodes,['split','arm','added_steps','start','gait','symptom','fast_short'])
    write(dest/'Phase4E12-Report.md','\n'.join(lines))
    print(f'{len(dataset)}/{N_SETS} evaluation sets · {len(episodes)} trials · {status}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('results', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    build(args.results,args.output)
