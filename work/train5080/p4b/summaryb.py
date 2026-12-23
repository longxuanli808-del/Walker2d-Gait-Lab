"""Verify deployment, run integrity and fixed comparisons, then publish English CSVs."""
from fetchb import root,res,diag,sha,read,here,run,dest,plan,jobkey
from protocol import assess, verdict, cases
from statistics import mean
from shutil import copyfile
import csv
import json


def csvfile(name,rows):
    columns = dict.fromkeys(k for r in rows for k in r)
    out = dest/('Phase4B-'+name+'.csv')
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
    metrics, episodes, summary = [], [], []
    for i,(r,(stage,case,seed)) in enumerate(zip(pairs,plan),1):
        steps = r['steps']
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
            arms.append(rows)
            context = dict(pair=i,stage=stage,case=case,seed=seed,arm='R'+arm,training_steps=steps)
            for x in rows:
                episodes.append(dict(**context,matched=x['start'] in r['starts'],**x))
            dat = [json.loads(s) for s in (job/'metrics.jsonl').read_bytes().splitlines()]
            assert dat[-1]['steps']==steps and dat[0]['steps']==0
            assert all(prev['steps'] < new['steps'] for prev,new in zip(dat,dat[1:]))
            metrics.append(dict(**context,seconds=sm['elapsed'],steps_s=round(steps/sm['elapsed'],2),
                min_available_GiB=min(m['availableGiB'] for m in dat),
                peak_job_RSS_GiB=max(m['rssGiB'] for m in dat),
                episodes=sm['episodes'],end_utc=sm['completed'],initial_weights=sm['initial']))
            prefix = 'R'+arm+'_'
            row.update({prefix+k:v for k,v in r['R'+arm].items()})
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
