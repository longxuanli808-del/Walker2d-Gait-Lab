from send import download,out,here
import csv,io,json,sys,zipfile
from statistics import mean
sys.path.insert(0,str(here.parent/'p4e22/src'))
from compare19 import score_panel,compare
z=download(23) if not (here/'end.zip').exists() else zipfile.ZipFile(here/'end.zip')
def load(k):return json.loads(z.read(k+'.json'))
progress=load('progress')
assert progress['status']=='done' and progress['completed']==56
d=out/'Phase4E23'
targets=json.loads((here/'src/targets.json').read_bytes())
old=zipfile.ZipFile(here.parent/'p4e22/end.zip')
rows=[]; scores={};pairs=[]
for key,entry in sorted(targets.items()):
    seed,arm=key.split('-');name={'R':'Rapid','F':'Flight','T':'Toe'}[arm[0]]
    for cp in entry['cps']:
        step=cp['steps'];path=key+'/'+str(step)
        r=load(path+'/score')
        assert r['checkpoint']==cp and int(seed)==r['seed'] and r['stage']==arm
        meta=load(path+'/trajectories')
        assert meta['sha256']==r['trace_sha256']
        assert len(r['rows'])==20
        if load(path+'/verified')['final']:
            assert r['rows']==json.loads(old.read(seed+'/'+arm+'/score.json'))['rows']
        score_panel(name,r,meta['starts'],True)
        scores[key,step]=r
        g=[x for x in r['rows'] if x['gait']]
        rows.append(dict(track=name,seed=seed,arm=arm,steps=step,walks=len(g),affected=r['symptom_n'],unknown=r.get('unscored',0),strict=r['strict_walks'],early=20-r['full'],
           **{k:mean(x[k] for x in g) if g and all(x[k]!=None for x in g) else None for k in ('unloaded','step_hz','placement_m','post_speed','no_lower')},trace_sha256=r['trace_sha256']))
        if arm[-1]!='0':
            v=compare(name,scores[seed+'-'+arm[0]+'0',step],r)
            pairs.append(dict(track=name,seed=seed,steps=step,control_walks=v['walks'][0],repair_walks=v['walks'][1],matched=v['matched'],target=v['target_text'],decision=v['status']))
for fn,rr in [('Checkpoints',rows),('Paired',pairs)]:
    with (d/(fn+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
for r in rows:
    print(r['seed'],r['arm'],r['steps']//1000000,str(r['walks'])+'w',r['affected'],'air',round(100*(r['unloaded'] or 0),1))
print('Done:',progress)
