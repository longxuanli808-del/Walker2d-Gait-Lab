from pathlib import Path
import csv,sys,hashlib,math,json,statistics
from datetime import datetime
src=Path(sys.argv[1])
folder=Path(__file__).resolve().parent
top=folder.parent
dest=folder/('review' if '--preview' in sys.argv else 'verified')
dest.mkdir(exist_ok=True)
manifest=json.loads((src/'manifest.json').read_text())
for f,digest in manifest.items():
    local=(top/'check' if f=='requirements-lock.txt' else top/'project')/f
    assert hashlib.sha256(local.read_bytes()).hexdigest()==digest,local
assert manifest==json.loads((top/'bench/complete/results/benchmarks/b01/manifest.json').read_text())
expected=[(name,device,n) for name in ('Walker2d-v5','Humanoid-v5') for n in [1,4,8,16] for device in ('cpu','cuda')]
rows=[]
for f in sorted(src.glob('*_*.json')):
    r=json.loads(f.read_text())
    assert (r['env'],r['device'],r['n_envs'])==expected[int(r['group'].split('/')[0])-1]
    assert f.stem=='{env}_{device}_{n_envs}'.format(**r)
    assert r['run']=='b02' and r['threads']==1
    assert r['seed']==42 and r['weights_changed'] and r['finite'] and r['steps']==65536
    assert r['n_epochs']==10 and r['batch_size']==256 and r['warmup']==2048 and r['rollout']==2048
    assert math.isclose(r['fps'],r['steps']/r['seconds'],rel_tol=1e-6),f
    samples=r.pop('samples')
    it=r.pop('iterations')
    assert len(it)==32 and samples and it[-1]['elapsed']==r['seconds']
    prev=0
    for idx,i in enumerate(it,1):
        assert i['steps']==2048*idx and i['elapsed']>prev
        assert math.isclose(i['elapsed']-prev,i['update']+i['rollout_and_overhead'],abs_tol=1e-6)
        assert math.isclose(i['steps']/i['elapsed'],i['fps'],rel_tol=1e-6)
        prev=i['elapsed']
    for a,b in [('gpu_peak_mib','gpu_mib'),('gpu_temp_max','gpu_temp'),('gpu_util_max','gpu_util'),('ram_peak_pct','ram')]:
        vals=[x[b] for x in samples if b in x]
        assert vals and max(vals)==r[a],(f,a)
    assert round(min(x['free'] for x in samples),3)==r['ram_min_avail_gib']
    assert len(samples)>2 and math.isclose(statistics.mean(s['cpu'] for s in samples[1:]),r['cpu_avg'],abs_tol=0.001)
    assert all(0<=s['ram']<=100 and 0<=s['cpu']<=100 for s in samples)
    assert bool(r['torch_alloc_mib'])==(r['device']=='cuda')
    r.update(num_samples=len(samples),update_total_seconds=sum(x['update'] for x in it),other_total_seconds=sum(x['rollout_and_overhead'] for x in it))
    assert math.isclose(r['update_total_seconds']/32,r['mean_update_seconds'],abs_tol=1e-6)
    rows.append(r)
rows.sort(key=lambda x:int(x['group'].split('/')[0]))
if '--preview' not in sys.argv:
    assert [(r['env'],r['device'],r['n_envs']) for r in rows]==expected
    assert sum(r['steps'] for r in rows)==1048576
    assert (src/'progress.log').read_text().count('步/秒')>=16
    assert '16/16 基准测试已完成' in (src/'progress.log').read_text()
    for before,after in zip(rows,rows[1:]):
        assert (datetime.fromisoformat(after['time_utc'])-datetime.fromisoformat(before['time_utc'])).total_seconds()>=before['seconds']-.01
(dest/'benchmarks.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
with (dest/'benchmarks.csv').open('w',encoding='utf-8-sig',newline='') as f:
    write=csv.DictWriter(f,fieldnames=list(rows[0]))
    write.writeheader()
    for r in rows:write.writerow({k:(round(x,5) if isinstance(x,float) else ('组 '+x if k=='group' else x)) for k,x in r.items()})
for r in rows:
    print(r['group'],r['env'],r['device'],r['n_envs'],'s %.2f  steps/s %.2f  cpu%% %.1f ram%% %.1f avail %.2f gpu%% %d MiB %d C %d'%(r['seconds'],r['fps'],r['cpu_avg'],r['ram_peak_pct'],r['ram_min_avail_gib'],r['gpu_util_max'],r['gpu_peak_mib'],r['gpu_temp_max']))
print(len(rows),'verified, total timed seconds:',sum(r['seconds'] for r in rows))
