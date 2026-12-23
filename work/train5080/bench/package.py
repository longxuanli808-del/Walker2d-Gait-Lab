from pathlib import Path
import zipfile,shutil,hashlib,json
base=Path(__file__).resolve().parent
dst=base.parents[2]/'outputs/Train5080'
src=base/'complete'
assert dst.is_dir()
rows=json.loads((base/'verified/benchmarks.json').read_text())
assert len(rows)==16 and all(x['weights_changed'] for x in rows)
extra={'report.html':base/'report.html','benchmarks.json':base/'verified/benchmarks.json','benchmarks.csv':base/'verified/benchmarks.csv','README.txt':base/'README.txt','memory.txt':base/'memory.txt'}
content={q.relative_to(src).as_posix():q for q in src.rglob('*') if q.is_file() and q.relative_to(src).as_posix()!='results/benchmarks/b01/progress.log'}
content.update(extra)
for p in ('report.html','benchmarks.csv','memory.txt'):
    f=dst/('PPO-b01-'+p)
    shutil.copyfile(extra[p],f);f.chmod(0o600)
z=dst/'PPO-b01-records.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as pack:
    for name,f in sorted(content.items()):
        pack.write(f,'PPO-b01/'+name)
    pack.writestr('PPO-b01/SHA256SUMS.txt',''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+name+'\n' for name,f in sorted(content.items())))
z.chmod(0o600)
with zipfile.ZipFile(z) as pack:
    assert pack.testzip() is None
    assert len(pack.namelist())==len(content)+1
    assert len([n for n in pack.namelist() if 'tfevents' in n])==16
    print(z,len(content),'files')
for r in rows:
    if r['n_envs']==16:
        print(r['env'],r['device'],'time',r['seconds'],'total update',r['update_total_seconds'],'remaining',r['other_total_seconds'],'mins/1M',1e6/r['fps']/60,'torch',r['torch_alloc_mib'])
print('totals',sum(r['steps'] for r in rows),sum(r['warmup'] for r in rows))
