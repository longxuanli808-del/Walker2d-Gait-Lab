from fetch4 import *
from datetime import datetime
from shutil import copyfile
from statistics import mean
import csv,html
from protocol import cases,assess,verdict
def csvfile(name,rows):
    columns=dict.fromkeys(k for r in rows for k in r)
    with (dest/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(columns))
        w.writeheader();w.writerows(rows)
    copyfile(dest/(name+'.csv'),root/(name+'.csv'))
def process():
    lock=read(res/'locked.json')
    queue=read(res/'queue.json')
    records=read(res/'results.json')
    pairs=records['results']
    assert len(pairs)==queue['completed']
    assert lock['plan']==list(map(list,plan))
    assert verdict(pairs)==records['verdict']
    for k,h in lock['files'].items():
        assert sha((root/'training'/run/k).read_bytes())==h
    metrics=[];episodes=[];summary=[]
    for r,(stage,case,seed) in zip(pairs,plan):
        steps=r['steps']
        assert steps==(2000000 if stage=='pilot' else 10000000)
        arms=[];initial=[];row={k:r[k] for k in ('stage','case','seed','steps','matched','R0_hits','R1_hits')}
        for arm in '01':
            group=case+arm;key=jobkey(group,seed)
            job=res/key
            config=read(job/'config.json')
            assert config['seed']==seed and config['group']==group and config['steps']==steps
            assert config['files']==lock['files'] and config['lock']==sha((root/'requirements-lock.txt').read_bytes())
            assert config['envs']==128 and config['workers']==4 and config['device']=='cpu'
            state=read(job/'state.json');sm=read(job/'summary.json')
            assert state['status']=='done' and sm['reloaded'] and sm['steps']==steps
            initial.append(sm['initial'])
            ck=read(job/'checkpoints.json')
            assert [x['steps'] for x in ck]==config['save']
            for chk in ck:
                for ext,name in (('zip','model'),('pkl','norm')):
                    assert sha((root/'checkpoints'/run/key/('step-%s.%s'%(chk['steps'],ext))).read_bytes())==chk[name]
            label=f's{seed}-{group}-{steps//1000000}M'
            meta=read(diag/(label+'.json'))
            assert meta['checkpoint']==ck[-1] and meta['train_seed']==seed and meta['group']==group
            rows=read(diag/(label+'.scores.json'))['episodes'];arms.append(rows)
            context=dict(stage=stage,case=case,seed=seed,arm='R'+arm,training_steps=steps)
            for x in rows:
                episodes.append(dict(**context,matched=x['start'] in r['starts'],**x))
            dat=[json.loads(s) for s in (job/'metrics.jsonl').read_bytes().splitlines()]
            assert dat[-1]['steps']==steps and dat[0]['steps']==0
            metrics.append(dict(**context,seconds=sm['elapsed'],steps_s=round(steps/sm['elapsed'],2),
                min_available_GiB=min(m['availableGiB'] for m in dat),peak_job_RSS_GiB=max(m['rssGiB'] for m in dat),
                episodes=sm['episodes'],end_utc=sm['completed'],initial_weights=sm['initial']))
            row.update({'R'+arm+'_'+k:v for k,v in r['R'+arm].items()})
            for k in ('post_speed','signed_mean_deg','tilt_deg','minor','unloaded','switch_hz','slip_fraction'):
                values=[x[k] for x in rows if x['start'] in r['starts']]
                row['R'+arm+'_matched_'+k]=mean(values) if values else None
        assert initial[0]==initial[1]
        assert assess(stage,case,seed,*arms)=={k:v for k,v in r.items() if k not in ('steps','time')}
        row.update({'gate_'+k:v for k,v in r['gates'].items()});row['passed']=r['passed'];row['completed_utc']=r['time']
        summary.append(row)
    assert len(set(x['initial_weights'] for x in metrics))==len(summary)
    assert len(list(diag.glob('*.npz')))==2*len(summary)
    if queue['status']=='done':
        assert len(summary)==len(plan)==9 and sum(r['training_steps'] for r in metrics)==132000000
    csvfile('Phase4-Pairs',summary)
    csvfile('Phase4-Episodes',episodes)
    csvfile('Phase4-Compute',metrics)
    print(len(episodes),'episodes',sum(r['training_steps'] for r in metrics),'steps',min(r['min_available_GiB'] for r in metrics),'GiB min available')
    for x in summary:print(x['case'],x['seed'],x['matched'],x['R0_hits'],x['R1_hits'],x['R1_walking'],x['passed'])
    print(records['verdict'])
    return records,summary,metrics
if __name__=='__main__':process()
