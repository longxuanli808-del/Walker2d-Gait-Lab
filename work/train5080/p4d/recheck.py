"""Re-score published diagnostic bundles. No policy imports or remote access."""
import csv,hashlib,json,sys
from pathlib import Path
from statistics import mean

import numpy as np

here=Path(__file__).resolve().parent
out=here.parents[2]/'outputs'/'Train5080'/'Phase4D'/'Review'
sys.path.insert(0,str(here/'src'))
import detector,measures
from measures import CHECKS

SOURCES={'p3':'p3gait01','p4':'p4walk01','p4b':'p4b01','p4c':'p4c02'}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def write(name,rows):
    columns=list(dict.fromkeys(k for r in rows for k in r))
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,columns)
        w.writeheader()
        w.writerows(rows)


def scan(f,stage):
    spec=read(f.with_suffix('.json'))
    prev=read(f.with_suffix('.audit.json' if stage=='p3' else '.scores.json'))
    scored={x['start']:x for x in prev['rows' if stage=='p3' else 'episodes']}
    assert sha(f)==spec['sha256'] and list(scored)==spec['starts']
    rows=[]
    with np.load(f,allow_pickle=False) as data:
        for x in spec['episodes']:
            start=str(x['start'])
            q,z=data['p'+start],data['f'+start]
            a=dict(x)
            a.update(detector.evaluate(x,q,z,detector.P['threshold_bw']))
            old=scored[x['start']]
            assert old.get('legacy_gait',old['gait'])==a['gait']
            assert old['initial_hash']==a['initial_hash']
            measures.inspect_walk(a,q,z,'reference')
            a['previous_pass']=old['gait']
            a['flight_walk']=bool(a['full'] and a['eligible'] and a['unloaded']<=.20 and
                                   all(a[k] for k in CHECKS[:-1] if k!='ground'))
            a['max_drag_s']=max(a['drag_r_s'],a['drag_l_s']) if a['full'] else None
            a['placement_rules_except_asym']=bool(a['symmetry_ok'])
            if a['full'] and a['step_asym'] is not None:
                # Reconstruct the unchanged strike-count, median and forward-fraction tests
                # so a sensitivity sweep may vary symmetry alone.
                import stride
                x1,_=stride._kinematics(q[125:1000].astype('f8'))
                diff=x1[:,0]-x1[:,1]
                good=True
                for k in (0,1):
                    starts=[i for i,j in stride._stances(z[500:,k])][1:]
                    vals=[(1-2*k)*np.interp(u/4.,np.arange(len(diff)),diff) for u in starts]
                    good=good and len(vals)>=3 and np.median(vals)>=.15 and 4*sum(s>=.1 for s in vals)>=3*len(vals)
                a['placement_rules_except_asym']=bool(good)
                assert a['symmetry_ok']==bool(good and a['step_asym']<=.25)
            a['failed_checks']=' | '.join(k for k in CHECKS[:-1] if not a[k]) if a['full'] else 'early termination'
            a.pop('symptom',None)
            rows.append(a)
    assert [a['start'] for a in rows]==spec['starts']
    return rows


def summarize(rows):
    metrics=['post_speed','step_r','step_l','step_asym','clear_r','clear_l','lead_changes',
             'switch_hz','step_hz','placement_m','peak20_bw','landing_bw','minor',
             'unloaded','period_cv','drag_r_s','drag_l_s']
    def count(k):
        return sum(bool(t[k]) for t in rows)
    result=dict(n=len(rows),complete=count('full'),original_pass=count('previous_pass'),
                phase3_rules=count('legacy_gait'),walk_10pct=count('gait'),walk_20pct=count('flight_walk'))
    result.update({k+'_passes':count(k) for k in CHECKS[:-1]})
    for k in metrics:
        vals=[x[k] for x in rows if x.get(k) is not None]
        result['mean_'+k]=round(mean(vals),6) if vals else None
        result['n_'+k]=len(vals)
    result['right_always']=sum(x['right_ahead']==1 for x in rows)
    result['left_always']=sum(x['left_ahead']==1 for x in rows)
    result['fast_short_among_walks']=sum(bool(x['gait'] and x['fast_short']) for x in rows)
    result['hard_landings_among_walks']=sum(bool(x['gait'] and x['hard_landing']) for x in rows)
    result['excess_flight_among_walks']=sum(bool(x['flight_walk'] and x['excess_flight']) for x in rows)
    return result


def sensitivity(rows):
    # Only one parameter changes at a time. All other tests stay fixed.
    for key,values,kind,test in (
        ('drag_ok',[.08,.12,.16],'drag_duration_s',lambda x,v:x['max_drag_s']<v),
        ('period_ok',[.20,.30,.40],'interval_cv',lambda x,v:x['period_cv'] is not None and x['step_span_s']>=5 and x['period_cv']<=v),
        ('symmetry_ok',[.20,.25,.30],'relative_asymmetry',lambda x,v:x['placement_rules_except_asym'] and x['step_asym']<=v),
        ('ground',[.05,.10,.15],'unsupported_share',lambda x,v:x['unloaded']<=v)):
        for v in values:
            selected=[x for x in rows if x['full'] and test(x,v)]
            valid=[x for x in selected if x['eligible'] and all(x[k] for k in CHECKS[:-1] if k!=key)]
            if v==values[1]:
                assert len(valid)==sum(x['gait'] for x in rows)
                assert len(selected)==sum(x[key] for x in rows)
            yield dict(parameter=kind,threshold=v,primary=(v==values[1]),total=len(rows),
                       individual_pass=len(selected),all_pass=len(valid))


def describe(summaries,allrows,sens):
    def select(source,name):
        return next(t for t in summaries if t['source']==source and t['label']==name)
    b101=select('p3gait01','s101-B-10M')
    pair9=select('p4walk01','s6103-load1-10M')
    p4b=select('p4b01','s8101-cadence1-10M')
    p4c=select('p4c02','s7201-cadence1-2M')
    original=[r for r in allrows if r['previous_pass']]
    common=[r for r in allrows if r['legacy_gait']]
    differences=[r for r in allrows if r['legacy_gait'] != r['previous_pass']]
    assert all(r['source']=='p4c02' and r['legacy_gait'] for r in differences)
    leading=[r for r in original if r['lead_ok']]
    forward=[r for r in leading if r['placement_rules_except_asym']]
    assert forward and all(r['label']==b101['label'] and not r['symmetry_ok'] for r in forward)
    symmetry=[r for r in allrows if r['symmetry_ok']]
    joint_max=max(sum(row['all_pass'] for row in sens if row['parameter']==key and row['threshold']==v)
                  for key,v in {(r['parameter'],r['threshold']) for r in sens})
    report=['# Walking audit before Phase 4D',
      '',
      '## Decision',
      '',
      'Treat earlier policies as references or failure examples. The next comparison needs a baseline and a repair that both walk. A fall, a stationary trial or a persistent leading foot cannot count as removal of the target fault.',
      '',
      '| Archive | Policy checkpoints | Trials | Completed 8 s | Passed original screen | Passed revised walking checks¹ |',
      '|---|---:|---:|---:|---:|---:|']
    for name in SOURCES.values():
        subset=[t for t in summaries if t['source']==name]
        counts=[sum(x[k] for x in subset) for k in ('n','complete','original_pass','walk_10pct')]
        report.append('| '+name+' | '+' | '.join(map(str,[len(subset)]+counts))+' |')
    report += [
      '',f'¹ All {len(allrows)} archived trial records use a common 10% unsupported-time limit in this column. The separate flight experiment allows up to 20% in both arms. The archive includes completed scored checkpoints only. Training previews, unfinished pairs and the interrupted 4C launch are excluded. Each trial is a reset of a policy. Counts across checkpoints include shared starts and repeated fits.',
      '', '## What limited acceptance',
      '',
      f"Each record is one evaluation of a saved policy from a specified starting state. Of {len(allrows)} trials from {len(summaries)} checkpoints, {sum(r['full'] for r in allrows)} lasted the full eight seconds. Applying only the same Phase 3 criteria to all archives gives {len(common)} passes. Using the criteria in effect at the time gives {len(original)}. The difference comes from {len(differences)} Phase 4C trials that failed its added checks.",
      '',
      'The following breakdown assigns each previously accepted trial to its first failure in the order shown. Errors can overlap. The order only explains the counts.',
      '',
      '| Check | Entered | Failed here | Remaining |',
      '|---|---:|---:|---:|',
      f'| Both feet take sustained turns in front | {len(original)} | {len(original)-len(leading)} | {len(leading)} |',
      f'| Enough measured strikes, forward landings and adequate median separation | {len(leading)} | {len(leading)-len(forward)} | {len(forward)} |',
      f'| Relative difference between median right and left placements at most 25% | {len(forward)} | {len(forward)} | 0 |',
      '',
      'The last group consists entirely of Phase 3 B101 at 10M. Placement is the horizontal distance from the trailing foot center to the landing foot center at touchdown. The relative gap is the absolute difference of the two side medians divided by their mean. These trials also triggered the near-floor motion flag. The 25% cutoff is an exploratory choice. Independent confirmation of its suitability for this task is pending.',
      '',
      f"Of {len(original)} previously accepted trials, {sum(not r['symmetry_ok'] for r in original)} missed the revised placement test. Of {len(symmetry)} trials that met this test across the archive, {sum(not r['pace'] and not r['upright'] and not r['ground'] for r in symmetry)} missed speed, posture and ground support simultaneously. A zero joint pass count does not establish that every policy was unable to walk.",
      '',
      f"Changing one threshold at a time gave at most {joint_max} joint passes. The sensitivity ranges were 80–160 ms for low-clearance motion, 0.20–0.40 for step-interval variability, 20–30% for placement asymmetry and 5–15% for unsupported time. Changes such as a different definition of step placement are outside this check. The archived sample lacks a clear passing example for empirical calibration. Future positive and negative examples need independent review.",
      '',
      '## Four examples',
      '',
      f"- **Phase 3, B101 at 10M.** The original screen accepted {b101['original_pass']}/20. Both feet exchanged the lead repeatedly in {b101['lead_ok_passes']}/20. Mean trial-median placement measured {100*b101['mean_step_r']:.1f} cm right and {100*b101['mean_step_l']:.1f} cm left. Relative asymmetry averaged {100*b101['mean_step_asym']:.1f}%. The symmetry test passed {b101['symmetry_ok_passes']}/20. The near-floor motion check passed {b101['drag_ok_passes']}/20. A foot skimming above the floor need not touch it.",
      f"- **Phase 4, pair 9 repair.** The right foot stayed ahead throughout the measured interval in {pair9['right_always']}/20 starts. The revised test accepted {pair9['walk_10pct']}/20.",
      f"- **Phase 4B, pair 3 repair.** Original passes were {p4b['original_pass']}/20. Sustained changes in lead passed {p4b['lead_ok_passes']}/20. A change of load can occur without one foot stepping past the other.",
      f"- **Phase 4C, first pilot repair.** Mean post-warm-up speed was {p4c['mean_post_speed']:.3f} m/s. Walking passed {p4c['walk_10pct']}/20. A low count of fast steps at this speed cannot demonstrate a fix.",
      '', '## Candidate sensor replays for calibration only',
      '',
      'The [25 fps preview ranking](Calibration-Previews.csv) covers the 22 other B101 and B302 checkpoints with saved model and normalization hashes. It excludes the 2M and 10M records already audited. The three closest references were B101 at 7,004,800, 6,000,000 and 8,000,000 steps. Estimated placement asymmetry at these checkpoints was 35–37%, already outside the 25% screen. No clear positive control emerged.',
      '',
      'One display start per policy (84000) gives geometric contact flags every 40 ms. The ranking script interpolates contact location at floor crossing and uses observed swing peaks. It filters resets, sparse or low steps, major lead bias, speed and posture. It prioritizes regular alternating steps over at least 5 s, then lower asymmetry. The recording cannot resolve brief contacts, 20 ms load peaks or slip. These exploratory rankings guide fresh sensor trials and remain outside the study counts.',
      '',
      '## How the screen works',
      '',
      'Scores use 7 s after a 1 s warm-up. The 125 Hz poses and 500 Hz load samples define each trial independently of the reward. Velocity must be 1.0–1.6 m/s. Mean foot loading must reach half of body weight. Mean absolute trunk tilt must stay at or below 10°. Each foot must deliver at least 30% of total impulse. Support must change at least once per second on average. Sustained loaded slip must occupy at most 10% of the interval.',
      '',
      'Both feet must lead for at least 25% of poses each, with at least seven changes of lead held for 40 ms at 10 cm separation. Each foot needs at least three measured strikes following a swing. At least 75% must land 10 cm ahead. Median placement must reach 15 cm per side, and the absolute difference must be at most 25% of the two medians’ mean. Each foot must clear 2 cm at the median swing peak, and at least 75% of swings must clear 1 cm.',
      '',
      'The added near-floor test flags 120 ms or more of continuous motion below 1 cm. Each 8 ms interval must show either unloaded horizontal motion faster than 0.20 m/s or contact slip above 0.20 m/s with at least 5% body-weight loading in at least three physics samples. This is a proxy for skimming or sliding. It does not prove frictional drag.',
      '',
      'Contact filtering discards bursts shorter than 8 ms above the 5% loading threshold, bridges interruptions shorter than 40 ms and requires 20 ms support. A verified step follows a complete swing with at least 1 cm lift and lands at least 10 cm in front. A repeated strike of the previous leading side earns no step. Require three alternating steps per foot, at least 5 s from first to last and an interval coefficient of variation at most 0.30.',
      '',
      '## Separate target variables',
      '',
      '- Rapid short steps require more than 5 verified steps per second **and** median placement under 30 cm. Frequency is the inverse mean alternating step interval. A support switch alone does not count.',
      '- At each verified touchdown, take the largest 20 ms mean of that foot’s load within the first 80 ms of stance, stopping at toe-off. Sort these peaks across both feet and take the lower 90th percentile at zero-based index floor(0.9 × (N − 1)). A result above four body weights requires at least two high strikes. The old combined peak across all stance times is included for comparison only.',
      '- Excess flight means more than 10% unsupported time. Only the flight comparison admits 10–20% as potentially walkable, to allow this specific fault. Above 20% fails both arms.',
      '',
      'The new labels replace upper limits on support switches and combined load in the old 4C definition. Treat them as task outcomes, independent of the shared walking checks. A target can be scored only on eligible walking trials. If none qualify, the numerator has no valid denominator.',
      '',
      '## Reproduction and scope',
      '',
      'Run the adjacent study scripts from work/train5080/p4d with Python and NumPy. Execute test_measures.py before recheck.py. The audit validates raw archive SHA-256 values and reproduces the Phase 3 detector decisions before applying the new tests. Original files remain unchanged. The rules are exploratory engineering choices informed by earlier trials. The synthetic tests establish specific software behavior. Independent fresh runs and blinded movement review are needed to validate the thresholds.',
      '',
      '- [Checkpoint counts](Checkpoints.csv) include trial means and their nonmissing denominators. Measurements include failed gait when a value can still be calculated.',
      '- [Trial records](Episodes.csv) list one row per diagnostic start. Blank fields indicate unavailable measurements. Raw target flags are descriptive outside walking trials.',
      '- [Sensitivity](Sensitivity.csv) varies one cutoff at a time under the reference definition. The primary column identifies the chosen value.',
      '- [Inputs](Inputs.csv) lists hashes for the original trial arrays and the detector source.']
    return '\n'.join(report)+'\n'


def main():
    measures.selftest()
    out.mkdir(exist_ok=True,parents=True)
    allrows=[];summaries=[];sens=[];inputs=[]
    for stage,run in SOURCES.items():
        directory=here.parent/stage/'archive'/'results'/run/'diagnostics'
        files=sorted(directory.glob('s*.npz'))
        assert files
        for f in files:
            spec=read(f.with_suffix('.json'))
            rows=scan(f,stage)
            prefix=dict(source=run,label=f.stem,seed=spec['train_seed'],group=spec['group'],training_steps=spec['steps'])
            summaries.append(dict(prefix,**summarize(rows)))
            sens.extend(dict(prefix,**s) for s in sensitivity(rows))
            allrows.extend(dict(prefix,**r) for r in rows)
            for v in (f,f.with_suffix('.json'),f.with_suffix('.audit.json' if stage=='p3' else '.scores.json')):
                inputs.append(dict(path=v.relative_to(here.parent).as_posix(),sha256=sha(v)))
    for f in ('detector.py','stride.py','measures.py','rules.json'):
        v=here/'src'/f
        inputs.append(dict(path=v.relative_to(here.parent).as_posix(),sha256=sha(v)))
    for v in (Path(__file__).resolve(),here/'test_measures.py'):
        inputs.append(dict(path=v.relative_to(here.parent).as_posix(),sha256=sha(v)))
    print(len(summaries),'scored checkpoints,',len(allrows),'trial records')
    report=describe(summaries,allrows,sens)
    write('Episodes.csv',allrows)
    write('Checkpoints.csv',summaries)
    write('Sensitivity.csv',sens)
    write('Inputs.csv',inputs)
    (out/'Walking-Audit.md').write_text(report,encoding='utf8')
    print(report.split('## How')[0])

if __name__=='__main__':
    main()
