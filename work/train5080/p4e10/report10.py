"""Rebuild the 4E.10 English report using only archived scores and Python's standard library."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
from statistics import mean, median

RESUME = 2_000_000
END = 10_000_000
DEVELOPMENT = tuple(range(RESUME, END + 1, 2_000_000))
SPLITS = {'held': (510000, (RESUME, END)), 'development': (481000, DEVELOPMENT)}
N_SETS = sum(1 + 2 * len(steps) for _, steps in SPLITS.values())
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
    write(dest / f'Phase4E10-{name}.csv', buf.getvalue())


def trials(folder, split, arm, step):
    tag = f's47401-heel{int(arm=="H")}-{step}S' + ('-hold' if split == 'held' else '')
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


def pairs(split, arm, step, source, rows, left='Source', left_steps=0):
    """Pair either the same fit across budgets, the shared source, or U vs H."""
    longitudinal = left_steps < step
    require((left == 'Source' and left_steps == 0)
            or (left == arm and left_steps == RESUME and step == END)
            or (left == 'U' and arm == 'H' and left_steps == step), 'Invalid comparison')
    require(len(source)==len(rows)==20 and
            all((a['start'],a['initial_hash'])==(b['start'],b['initial_hash']) for a,b in zip(source,rows)),
            'Mismatched comparison starts')
    selected = [(a,b) for a,b in zip(source,rows) if matched(a,b)]
    clean = [(a,b) for a,b in selected if longitudinal and not a['fast_short']]
    repaired = [(a,b) for a,b in clean if a['symptom'] and not b['symptom']]
    n = len(selected)
    result = dict(split=split, left=left, left_steps=left_steps, arm=arm, added_steps=step,
                  source_walks=sum(a['gait'] for a in source), walks=sum(b['gait'] for b in rows),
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
                  fast_return_starts=' '.join(str(a['start']) for a,b in clean if b['fast_short']))
    if left == 'Source':
        gates = {'fewer than 16 source walks': result['source_walks'] >= 16,
                 'fewer than 16 branch walks': result['walks'] >= 16, 'fewer than 10 matches': n >= 10,
                 'initial toe-support rate below 30%': n > 0 and 10*result['source_toe'] >= 3*n,
                 'toe-support rate above the 10% limit': n > 0 and 10*result['post_toe'] <= n,
                 'new hard landings': n > 0 and result['new_hard'] == 0}
        result.update(screen_pass=all(gates.values()) if n else None,
                      decision='Unassessable' if not n else 'Passed' if all(gates.values()) else
                      'Failed (' + ', '.join(k for k,v in gates.items() if not v) + ')')
    return result


def ratio(value, total):
    return f'{value}/{total}' if total and value is not None else '—'


def fmt(value, scale=1):
    return '—' if value is None else f'{value*scale:.2f}'


def keyline(d):
    return f"| {d['arm']} | +{d['added_steps']:,} |"


def direct_comparison(p):
    n = p['matches']
    if not n:
        return 'The direct U versus H comparison has no matched walks.'
    return (f"Of {n} walks matched directly between U and H at +10 million steps, "
            f"{p['source_toe']} in U and {p['post_toe']} in H showed persistent toe support. "
            f"Rapid short steps occurred in {p['left_fast']} in U and {p['right_fast']} in H. "
            f"Mean heel clearance changed by {p['delta_heel_cm']:+.2f} cm in H relative to U.")


def joint_comparison(source, control, repair):
    joint = [(s,u,h) for s,u,h in zip(source,control,repair) if matched(s,u,h)]
    clean = [(s,u,h) for s,u,h in joint if not s['fast_short']]
    n = len(joint)
    if not n:
        return 'No starts had comparable walks across the source and both branches.'
    event = [ratio(sum(t[i]['symptom'] for t in joint), n) for i in (1,2)]
    if not clean:
        recurrence = 'No matched source walks were initially free of rapid short steps.'
    else:
        counts = [ratio(sum(t[i]['fast_short'] for t in clean), len(clean)) for i in (1,2)]
        recurrence = f'Rapid short steps returned in {counts[0]} for U and {counts[1]} for H among initially clear matches.'
    return (f'{n} of 20 starts qualified for all three models with a speed range of at most 0.20 m/s. '
            f'Persistent toe support occurred in {event[0]} for U and {event[1]} for H. ' + recurrence)


def extension_comparison(lines, comparisons):
    selected = [p for p in comparisons if p['split']=='held' and p['left_steps']==RESUME
                and p['added_steps']==END and p['left']==p['arm']]
    lines.extend(['## Secondary comparison within each branch', '',
                  'These pairs isolate changes during the additional 8 million steps. Both budgets use the same new held-out starts. The earlier Phase 4E.9 evaluation used different starts.', ''])
    if not selected:
        lines.extend(['Waiting for paired evaluations at +2M and +10M.', ''])
        return
    lines.extend(['| Fit | Matches | Toe at +2M | Toe at +10M | Resolved | New toe cases | Heel change (cm) | Rapid returns | Returns after toe correction | New hard landings |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for p in selected:
        n = p['matches']
        lines.append(f"| {p['arm']} | {n}/20 | {ratio(p['source_toe'],n)} | {ratio(p['post_toe'],n)} | "
                     f"{ratio(p['toe_resolution'],p['source_toe'])} | "
                     f"{ratio(p['toe_new'],n-p['source_toe'] if n else 0)} | {fmt(p['delta_heel_cm'])} | "
                     f"{ratio(p['fast_return'],p['fast_eligible'])} | "
                     f"{ratio(p['fast_return_after_toe_clear'],p['toe_cleared_fast_eligible'])} | "
                     f"{ratio(p['new_hard'],n)} |")
    lines.extend(['', 'Resolved cases start with toe support at +2M. New cases start without it. Heel change is +10M minus +2M. Rapid returns count only walks without rapid short steps at +2M. A dash means there were no eligible pairs.', ''])


def section(lines, records, contrasts):
    if not records:
        lines.extend(['Awaiting evaluation.', ''])
        return
    lines.extend(['| Fit | Added steps | Full 8 s | Walks | Toe / walks (2 cm) | Toe at 1 cm | Toe at 3 cm | Rapid / walks | Clear walks / starts |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in records:
        n = r['walking']
        lines.append(f"{keyline(r)} {r['full']}/20 | {n}/20 | {ratio(r['toe_n'],n)} | "
                     f"{ratio(r['toe_1cm_n'],n)} | {ratio(r['toe_3cm_n'],n)} | "
                     f"{ratio(r['fast_n'],n)} | {r['walks_without_either']}/20 |")
    lines.extend(['', 'Clear walks pass the walking checks and show neither persistent toe support nor rapid short steps.', '',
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


def build(folder, dest):
    folder, dest = Path(folder), Path(dest)
    q = folder/'queue.json'
    status = json.loads(q.read_bytes()).get('status','waiting') if q.is_file() else 'waiting'
    dataset, summary, comparisons, episodes = {}, [], [], []
    states = {}
    for split, (_,steps) in SPLITS.items():
        for step in (0,*steps):
            for arm in (['Source'] if step == 0 else ['U','H']):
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
                if step:
                    src = dataset.get((split,0,'Source'))
                    if src:
                        comparisons.append(pairs(split,arm,step,src,rows))
                    control = dataset.get((split,step,'U'))
                    if arm=='H' and control:
                        comparisons.append(pairs(split,arm,step,control,rows,left='U',left_steps=step))
                    previous = dataset.get((split,RESUME,arm))
                    if step==END and previous:
                        comparisons.append(pairs(split,arm,step,previous,rows,left=arm,left_steps=RESUME))
    require(set(states.get('held',[])).isdisjoint(states.get('development',[])), 'Initial states overlap')
    if status=='done':
        require(len(dataset)==N_SETS and len(episodes)==20*N_SETS, 'Completed run has missing trials')
    lines = ['# Walker2d | Heel lowering and the return of rapid short steps', '',
             f'Phase 4E.10 · {status} · {len(dataset)}/{N_SETS} evaluation sets available · training seed 47401', '',
             'The shared source (+0) is the Phase 4E.7 C model at 8 million steps. In Phase 4E.9 each branch trained for 2 million more steps. This extension resumes each branch at its own +2M checkpoint and adds 8 million steps to reach +10M. Added steps always count from the shared source.', '',
             'U keeps the C reward. H retains the heel-lowering term added in Phase 4E.9, including a bonus for two consecutive low samples under load. Both retain the rapid-step reward.', '',
             '## Primary endpoint on held-out starts', '']
    primary = next((p for p in comparisons if p['split']=='held' and p['left']=='Source'
                    and p['arm']=='H' and p['added_steps']==END),None)
    if primary:
        p = primary
        lines.append(f"**Toe screen for H at +10,000,000 steps** · {p['decision']}. H passed the walking checks on {p['walks']} of 20 starts.")
        if p['matches']:
            lines.append(f"Among {p['matches']} matched walks, {p['source_toe']} showed persistent toe support before training and {p['post_toe']} after. Toe support resolved in {p['toe_resolution']} and appeared in {p['toe_new']} previously unaffected walks.")
        else:
            lines.append('No start produced comparable walks in both the source and H. The repair effect could not be assessed.')
        if p['fast_eligible']:
            signal = 'Warning. ' if p['fast_return'] else ''
            lines.append(f"{signal}Rapid short steps returned in {p['fast_return']}/{p['fast_eligible']} initially clear matches.")
        else:
            lines.append('No eligible matches for assessing the return of rapid short steps.')
        lines.append('')
    else:
        lines.extend(['Primary comparison pending.' if status not in ('done','failed') else 'Primary comparison unavailable.', ''])
    direct = next((p for p in comparisons if p['split']=='held' and p['left']=='U'
                   and p['arm']=='H' and p['left_steps']==p['added_steps']==END),None)
    if primary and primary['toe_cleared_fast_eligible']==0:
        lines.extend(['No matched walk met the criteria for both prior freedom from rapid short steps and toe correction. Recurrence after successful correction could not be assessed.', ''])
    elif primary:
        lines.extend([f"Of {primary['toe_cleared_fast_eligible']} matched walks initially free of rapid short steps in which toe support resolved, {primary['fast_return_after_toe_clear']} showed rapid short steps after training.", ''])
    if direct:
        lines.extend([direct_comparison(direct),''])
        if direct['matches'] and direct['source_toe']==direct['post_toe']==direct['matches']:
            lines.extend(['Every walk in the direct U and H comparison still showed persistent toe support.', ''])
    joint = [dataset.get(('held',step,arm)) for step,arm in [(0,'Source'),(END,'U'),(END,'H')]]
    if all(joint):
        lines.extend([joint_comparison(*joint),''])
    extension_comparison(lines, comparisons)
    for split in SPLITS:
        if split=='development':
            lines.extend(['## Development checkpoints', '', 'These checkpoints describe the training trajectory. Only the held-out source to H comparison at +10 million steps is primary.', ''])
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
    if primary:
        lines.extend(['## Why walks were excluded', '',
         '| Held-out fit | Added steps | Ended before a full trial | Completed but failed walking checks | Passed |',
         '|---|---:|---:|---:|---:|'])
        for s in summary:
            if s['split']=='held':
                lines.append(f"{keyline(s)} {s['early']} | {s['other_failures']} | {s['walking']} |")
        lines.extend(['', 'Early terminations do not count as corrected walks. The [walk check counts](Phase4E10-Checks.csv) include all 20 starts per row. A trial can miss more than one check.', ''])
    lines.extend(['## Reading the comparisons', '',
        '- Each branch reloads its own Phase 4E.9 policy, Adam state and normalization statistics. Both reset the environments and random streams. Each uses CPU PPO with 128 environments, batches of 256, ten epochs per update and learning rate 0.000075. U controls for the extra training at the same learning rate.',
        '- Development starts 481000–481019 are shared with Phase 4E.9. Fresh held-out starts 510000–510019 are common to the source, both +2M policies and both +10M policies. These trials test variation in initial conditions with one training seed. Generalization across training seeds remains untested.',
        '- A walk must last eight seconds and pass all eleven walking checks. The final seven seconds are scored. Failed walks stay in the denominator of 20 for walking and clear walks. A dash indicates that the relevant measure has no denominator.',
        '- A stance counts as lowered if the modeled rear of the foot comes within 2 cm of the ground for two consecutive samples at 125 Hz under a load of at least 5% of body weight. At least three usable complete stances per foot are required. A walk shows persistent toe support when at least 80% of stances on either foot lack lowering. This simulation measure estimates foot posture from geometry and total foot load. It cannot measure pressure at the heel separately.',
        '- The 1 cm and 3 cm variants show sensitivity to the heel threshold. Only the 2 cm result enters the screen. Heel clearance and toe-down pitch are means of within-walk medians during loading. Other means also use only walking trials. The left and right percentages average the share of stances without lowering.',
        '- A match requires two walks from the same start and a speed gap of at most 0.20 m/s. Each comparison uses its own matches. The toe screen requires 16 walks per fit, 10 matches, at least 30% toe support before and at most 10% after, and zero new hard landings on matches.',
        '- Rapid short steps require more than 5 steps/s and a median forward foot separation below 30 cm. A return is counted only on matches initially free of rapid short steps. The correction subset further requires persistent toe support before and its absence after. Returns are separate warnings.',
        '- The hard landing flag uses the lower empirical 90th percentile of early landing loads, with a threshold above four times body weight. A new hard landing means the flag was absent on the left and present on the right.',
        '- In the pairs file, left and left_steps identify the earlier model or the U comparator. The arm and added_steps columns identify the right model. Source columns refer to the left model and changes are right minus left. The U to H comparisons at equal budgets have no recurrence score. Small matched sets may be unrepresentative.',
        '', '[Summary](Phase4E10-Summary.csv) · [Matched comparisons](Phase4E10-Pairs.csv) · [Episodes](Phase4E10-Episodes.csv)', ''])
    dest.mkdir(exist_ok=True,parents=True)
    export(dest,'Summary',summary,['split','arm','added_steps','walking','toe_n','fast_n'])
    export(dest,'Pairs',comparisons,['split','left','left_steps','arm','added_steps','matches','source_toe','post_toe','fast_return','fast_eligible'])
    export(dest,'Episodes',episodes,['split','arm','added_steps','start','gait','symptom','fast_short'])
    write(dest/'Phase4E10-Report.md','\n'.join(lines))
    print(f'{len(dataset)}/{N_SETS} evaluation sets · {len(episodes)} trials · {status}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('results', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    build(args.results,args.output)
