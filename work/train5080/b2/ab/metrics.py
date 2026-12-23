from collect_ab import state,dest,store,run,home,data
import csv,math,json
from pathlib import Path
def calc():
 allrows=[];train=[];mem=[];scores={};metas={};evrows=[]
 for k in 'AB':
    d=store/'results'/run/k
    t=[json.loads(x) for x in (d/'metrics.jsonl').read_text().splitlines()]
    assert len(t)==1566 and t[0]['steps']==0 and t[-1]['steps']==10000000 and all(y['steps']-x['steps'] in (3200,6400) for x,y in zip(t,t[1:]))
    assert sum(y['steps']-x['steps']==3200 for x,y in zip(t,t[1:]))==5
    mem.extend(t)
    train.extend([dict(group=k,**x) for x in t])
    metas[k]=json.loads((d/'summary.json').read_bytes())
    for f in sorted(d.glob('eval-*.json'),key=lambda p:int(p.stem.split('-')[1])):
        row=json.loads(f.read_bytes());v=row['metrics'];r=row['episodes']
        n=20 if v['steps']%2_000_000==0 else 5
        assert len(r)==n and [x['seed'] for x in r]==list(range(91000,91000+n))
        def total(key):return sum(x[key] for x in r)
        assert v['n']==n and v['completion']==total('success')
        for field,expect in [('samples',total('samples')),('tilt',total('abs_degrees')/total('samples')),('flight',total('flight')/total('samples')),('right',total('right')/total('samples')),('left',total('left')/total('samples')),('speed',total('speed')/n),('distance',total('distance')/n),('switches_per_s',total('switches')/total('seconds')),('native_return',total('raw_reward')/n)]:
            assert math.isclose(v[field],expect,abs_tol=1e-10),field
        scores.setdefault(v['steps'],{})[k]=v
        allrows.append(dict(group=k,**v))
        evrows.extend([dict(group=k,steps=v['steps'],**x) for x in r])
    print(k,'duration',round(metas[k]['elapsed'],1),'steps/s',round(1e7/metas[k]['elapsed']),'rss_peak',max(x['rssGiB'] for x in t))
 for file,rows in [('AB-Metrics.csv',allrows),('AB-Episodes.csv',evrows),('AB-Training.csv',train)]:
    with (dest/file).open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader();out.writerows(sorted(rows,key=lambda r:(r['steps'],r['group'])))
 assert len(scores)==12 and all(len(v)==2 for v in scores.values())
 print('Minimum available',min(x['availableGiB'] for x in mem),'peak %',max(x['ram'] for x in mem))
 for n,results in scores.items():
    print(n,*[k+' '+str(v['completion'])+'/'+str(v['n'])+' '+', '.join(str(round(v[f],4)) for f in ('speed','tilt','flight','switches_per_s')) for k,v in results.items()])
 return scores,mem,metas
if __name__=='__main__':calc()
