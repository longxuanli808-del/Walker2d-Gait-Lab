"""Exercise sync locally using remapped old Phase 4 fixtures. Never run remote commands."""
import sys
import json
import hashlib
import shutil
import subprocess
import zipfile
import tempfile
import types
from pathlib import Path
from html.parser import HTMLParser

base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(base/'src')]
import numpy as np
from protocol import inspect_walk,symptom
DIAG=base.parent/'p4/archive/results/p4walk01/diagnostics'

def old_data(file,case):
    meta=read(file.with_suffix('.json'))
    scores=read(file.with_suffix('.scores.json'))
    with np.load(file,allow_pickle=False) as arrays:
        for item in scores['episodes']:
            k=str(item['start'])
            inspect_walk(item,arrays['p'+k],arrays['f'+k])
            item['symptom']=symptom(case,item)
    return meta,scores
from protocol import plan, starts, jobkey, assess, verdict

def dump(f,x):
    f.write_text(json.dumps(x))

def read(f):
    return json.loads(f.read_bytes())

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def test(t):
    # Use an isolated local transport so this test cannot import the production deployer.
    run='p4c02'
    local=t/'local'
    local.mkdir()
    local_out=t/'outputs'
    local_out.mkdir()
    src=local/'src'
    shutil.copytree(base/'src',src)
    for name in ('verifyc.py',):
        shutil.copyfile(base/name,local/name)
    machine=t/'fakehost'
    machine.mkdir()
    (machine/'requirements-lock.txt').write_text('TEST FIXTURE')
    d=machine/'results'/run
    diag=d/'diagnostics'
    c=machine/'checkpoints'/run
    l=machine/'logs'/run
    for f in (diag,c,l):f.mkdir(parents=True)
    shutil.copytree(src,machine/'training'/run)
    files={f.name:sha(f) for f in src.iterdir() if f.suffix in ('.py','.json')}
    at='2026-12-15T21:00:00+00:00'
    dump(d/'locked.json',dict(files=files,plan=plan,time=at))
    (d/'started.txt').write_text(at)
    (l/'queue.log').write_text('Fixture queue only')
    fake=types.ModuleType('deployc')
    fake.here=local
    fake.run=run
    fake.dest=local_out
    fake.pre=f"""import sys,json,hashlib
from pathlib import Path
p=Path({str(machine)!r})
def safe(f):
    assert f.is_relative_to(p)
    return f
d=p/'results'/'{run}'
b=p/'training'/'{run}'
c=p/'checkpoints'/'{run}'
l=p/'logs'/'{run}'
"""
    def local_run(script,**kw):
        return subprocess.run([sys.executable,'-B','-I','-'],input=script.encode(),check=True,**kw)
    fake.remote=local_run
    sys.modules['deployc']=fake
    import nextc
    dump(d/'queue.json',dict(status='testing',completed=0))
    assert nextc.sync()['completed']==0
    assert not list(local_out.iterdir())
    results=[]
    for index,(stage,case,seed) in enumerate(plan,1):
        steps=2_000_000 if stage=='pilot' else 10_000_000
        orig={'cadence':'load','impact':'flight'}[case]
        oseed=(4+(index-1)//2)*1000+100+(3 if orig=='load' else 2)
        arms=[]
        for suffix in '01':
            group=case+suffix
            key=jobkey(group,seed)
            loc=d/key
            loc.mkdir()
            (c/key).mkdir()
            oldkey=orig+suffix+'-'+str(oseed)
            olddir=DIAG.parent/oldkey
            label=f's{seed}-{group}-{steps//1000000}M'
            old=DIAG/f's{oseed}-{orig}{suffix}-{steps//1000000}M.npz'
            meta,scores=old_data(old,case)
            newstarts=list(starts(stage,case))
            mapping=dict(zip(meta['starts'],newstarts))
            with zipfile.ZipFile(old) as zo, zipfile.ZipFile(diag/(label+'.npz'),'w',zipfile.ZIP_DEFLATED,compresslevel=1) as zn:
                for name in zo.namelist():
                    zn.writestr(f'{name[0]}{mapping[int(name[1:-4])]}.npy',zo.read(name))
            for item in (meta,scores):
                item['label']=label
                for row in item['episodes']:row['start']=mapping[row['start']]
            meta.update(sha256=sha(diag/(label+'.npz')),starts=newstarts,train_seed=seed,group=group)
            dump(diag/(label+'.json'),meta)
            dump(diag/(label+'.scores.json'),scores)
            arms.append(scores['episodes'])
            cfg=read(olddir/'config.json')
            cfg.update(seed=seed,group=group,files=files,lock=sha(machine/'requirements-lock.txt'))
            dump(loc/'config.json',cfg)
            for name in ('summary.json','state.json','metrics.jsonl','checkpoints.json','progress.log'):
                shutil.copyfile(olddir/name,loc/name)
            for chk in (DIAG.parents[2]/'checkpoints'/'p4walk01'/oldkey).iterdir():
                shutil.copyfile(chk,c/key/chk.name)
            (l/(key+'.log')).write_text('Fixture')
            (loc/'clip-0.json').write_text('EXCLUDED')
            (loc/'previews.json').write_text('EXCLUDED')
        rec=assess(stage,case,seed,*arms)
        rec.update(time=at,steps=steps)
        results.append(rec)
        dump(d/'results.json',dict(results=results,time=at,verdict=verdict(results)))
        dump(d/'queue.json',dict(status='done' if index==6 else 'training',completed=index))
        if index in (1,3,6):
            assert nextc.sync()['completed']==index
            html=(local_out/'Phase4C-Report.html').read_text()
            HTMLParser().feed(html)
            assert (f'{index} of 6 pairs checked' if index<6 else 'of 2 candidates qualified') in html
            with zipfile.ZipFile(local_out/'Phase4C-Records.zip') as written:
                assert not any('clip-' in name or 'previews.json' in name for name in written.namelist())
                assert len([name for name in written.namelist() if name.endswith('metrics.jsonl')])==index*2
                assert len(written.read('Phase4C-Episodes.csv').splitlines())==index*40+1
                assert len(written.read('Phase4C-Checks.csv').splitlines())==index*26+1
    assert nextc.sync(offline=True)['completed']==6
    incorrect=local/'archive/results'/run/'diagnostics/s7201-cadence0-2M.scores.json'
    doc=read(incorrect)
    x=doc['episodes'][0]
    x['lead_ok']=not x['lead_ok']
    dump(incorrect,doc)
    try: nextc.sync(offline=True)
    except RuntimeError as ex: assert 'lead_ok' in str(ex)
    else: raise ValueError('Tamper test missed a changed lead flag')
    print('PASS. All fixture data are temporary and excluded from real outputs.')


with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
    test(Path(tmp))

