"""Verify deployment, run integrity and fixed comparisons, then publish English CSVs."""
from fetchc import root,res,diag,sha,read,here,run,dest,plan,jobkey
from protocol import assess, verdict, cases, CHECKS
from statistics import mean
from shutil import copyfile
import csv
import json

# Every criterion uses the same denominator, including trials that ended early.
CRITERIA = {
    'full': ('Completion', 'Full 8 s without an early termination'),
    'pace': ('Speed', '1.0–1.6 m/s after warmup'),
    'upright': ('Trunk angle', 'Mean absolute tilt ≤10°'),
    'ground': ('Support', 'Time without effective support ≤10%'),
    'balanced': ('Foot load', 'Each foot supplies ≥30% of the total vertical impulse'),
    'alternating': ('Support changes', 'At least 1 effective support change per second'),
    'low_slip': ('Sustained slip', 'At most 10% of the interval with sustained slip'),
    'rate_ok': ('Switch rate', 'At most 5 effective support changes per second'),
    'load_ok': ('Peak foot load', 'Combined foot load ≤4 BW on every 20 ms moving average'),
    'lead_ok': ('Lead alternation', 'Each foot leads ≥25% of the time. At least 7 reversals between leads of ≥10 cm held for ≥40 ms.'),
    'symmetry_ok': ('Forward steps & symmetry', 'At least 3 strikes per foot. On each side ≥75% land ≥10 cm ahead and median lead ≥15 cm. Difference between medians ≤25% of their mean.'),
    'clearance_ok': ('Foot clearance', 'At least 3 swings per foot. Median peak clearance ≥2 cm on each side and ≥75% of swings reach 1 cm per side.'),
    'gait': ('All walking checks', 'Full and eligible with every check above passed in the same trial.'),
}
assert tuple(CRITERIA)==('full',*CHECKS)


def missed(row):
    if not row['full']:
        return 'early termination'
    failures = [] if row['eligible'] else [row['reason']]
    failures.extend(k for k in CHECKS[:-1] if not row[k])
    assert row['gait']==(len(failures)==0)
    return ' | '.join(failures)


def csvfile(name,rows):
    columns = dict.fromkeys(k for r in rows for k in r)
    out = dest/('Phase4C-'+name+'.csv')
    temp = out.with_suffix('.part')
    with temp.open('w',newline='',encoding='utf8') as f:
        w = csv.DictWriter(f,fieldnames=list(columns))
        w.writeheader()
        w.writerows(rows)
    temp.replace(out)
    copyfile(out,root/out.name)


def process():
    lock = read(res/'locked.json')
    queue = read(res/'queue.json')
    records = read(res/'results.json')
    pairs = records['results']
    assert 0 < len(pairs) == queue['completed'] <= len(plan)
    assert lock['plan'] == list(map(list,plan))
    assert verdict(pairs) == records['verdict']
    for name,h in lock['files'].items():
        assert sha((root/'training'/run/name).read_bytes()) == h
    envhash = sha((root/'requirements-lock.txt').read_bytes())
    metrics, episodes, summary, details = [], [], [], []
    for i,(r,(stage,case,seed)) in enumerate(zip(pairs,plan),1):
        steps = r['steps']
        assert (r['stage'],r['case'],r['seed']) == (stage,case,seed)
        assert steps == (2_000_000 if stage=='pilot' else 10_000_000)
        arms,initial = [],[]
        row = dict(pair=i,stage=stage,case=case,seed=seed,steps=steps,
                   matched=r['matched'],R0_hits=r['R0_hits'],R1_hits=r['R1_hits'])
        for arm in ('0','1'):
            group = case+arm
            key = jobkey(group,seed)
            job = res/key
            config = read(job/'config.json')
            assert config['seed']==seed and config['group']==group and config['steps']==steps
            assert config['files']==lock['files'] and config['lock']==envhash
            assert config['envs']==128 and config['workers']==4 and config['device']=='cpu'
            state = read(job/'state.json')
            sm = read(job/'summary.json')
            assert state['status']=='done' and sm['reloaded'] and sm['steps']==steps
            initial.append(sm['initial'])
            ck = read(job/'checkpoints.json')
            assert [x['steps'] for x in ck]==config['save']
            for checkpoint in ck:
                for ext,name in (('zip','model'),('pkl','norm')):
                    path = root/'checkpoints'/run/key/f"step-{checkpoint['steps']}.{ext}"
                    assert sha(path.read_bytes()) == checkpoint[name], path
            label = f's{seed}-{group}-{steps//1_000_000}M'
            meta = read(diag/(label+'.json'))
            assert meta['checkpoint']==ck[-1] and meta['train_seed']==seed and meta['group']==group
            rows = read(diag/(label+'.scores.json'))['episodes']
            assert len(rows)==20
            arms.append(rows)
            context = dict(pair=i,stage=stage,case=case,seed=seed,arm='R'+arm,training_steps=steps)
            for x in rows:
                episodes.append(dict(**context,matched=x['start'] in r['starts'],failed_checks=missed(x),**x))
            dat = [json.loads(s) for s in (job/'metrics.jsonl').read_bytes().splitlines()]
            assert dat[-1]['steps']==steps and dat[0]['steps']==0
            assert all(prev['steps'] < new['steps'] for prev,new in zip(dat,dat[1:]))
            metrics.append(dict(**context,seconds=sm['elapsed'],steps_s=round(steps/sm['elapsed'],2),
                min_available_GiB=min(m['availableGiB'] for m in dat),
                peak_job_RSS_GiB=max(m['rssGiB'] for m in dat),
                episodes=sm['episodes'],end_utc=sm['completed'],initial_weights=sm['initial']))
            prefix = 'R'+arm+'_'
            row.update({prefix+k:v for k,v in r['R'+arm].items() if k!='checks'})
            for k,(name,rule) in CRITERIA.items():
                hits = sum(x[k] for x in rows)
                if k in CHECKS:
                    assert r['R'+arm]['checks'][k] == hits
                row[prefix+'passes_'+k]=hits
                failed = [x for x in rows if not x[k]]
                details.append(dict(**context,check=k,name=name,criterion=rule,
                   passes=hits,nonpasses=len(failed),all_starts=len(rows),
                   incomplete=sum(not x['full'] for x in rows),
                   full_nonpasses=sum(x['full'] for x in failed),
                   failed_starts=' '.join(str(x['start']) for x in failed)))
            row[prefix+'legacy_passes'] = sum(x['legacy_gait'] for x in rows)
            row[prefix+'always_right'] = sum(x.get('right_ahead')==1 for x in rows)
            row[prefix+'always_left'] = sum(x.get('left_ahead')==1 for x in rows)
            for k in ('right_ahead','left_ahead','lead_changes','step_r','step_l','step_asym','clear_r','clear_l'):
                valid = [x[k] for x in rows if x.get(k) is not None]
                row[prefix+'mean_'+k] = mean(valid) if valid else None
                row[prefix+'observations_'+k] = len(valid)
            matched = [x for x in rows if x['start'] in r['starts']]
            for k in ('post_speed','signed_mean_deg','tilt_deg','minor','unloaded','switch_hz','peak20_bw','slip_fraction'):
                row[prefix+'matched_'+k] = mean(x[k] for x in matched) if matched else None
            row[prefix+'events_with_lost_support'] = sum(x['symptom'] and x['unloaded']>.10 for x in matched)
            row[prefix+'events_within_support_limit'] = sum(x['symptom'] and x['unloaded']<=.10 for x in matched)
            assert row[prefix+'events_with_lost_support']+row[prefix+'events_within_support_limit']==row[prefix+'hits']
        assert initial[0]==initial[1]
        assert assess(stage,case,seed,*arms)=={k:v for k,v in r.items() if k not in ('steps','time')}
        row.update({'gate_'+k:v for k,v in r['gates'].items()})
        row.update(passed=r['passed'],completed_utc=r['time'])
        summary.append(row)
    assert len(set(x['initial_weights'] for x in metrics))==len(summary)
    assert len(list(diag.glob('*.npz')))==2*len(summary)
    assert len(episodes)==40*len(summary)
    if queue['status']=='done':
        assert len(summary)==len(plan)==6 and sum(r['training_steps'] for r in metrics)==88_000_000
    csvfile('Pairs',summary)
    csvfile('Checks',details)
    csvfile('Episodes',episodes)
    csvfile('Compute',metrics)
    print(len(episodes),'episodes',sum(r['training_steps'] for r in metrics),'steps',
          min(r['min_available_GiB'] for r in metrics),'GiB minimum available')
    for x in summary:
        print(x['case'],x['seed'],x['matched'],x['R0_hits'],x['R1_hits'],x['R1_walking'],x['passed'])
    print(records['verdict'])
    return records,summary,metrics


if __name__=='__main__':
    process()
