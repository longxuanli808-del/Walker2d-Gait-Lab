"""Index the old archives without touching published material or live jobs."""
import csv,hashlib,zipfile,json
from pathlib import Path
root=Path(__file__).resolve().parents[3]/'outputs'/'Train5080'
out=root/'Phase4E'/'Exploration'
out.mkdir(exist_ok=True)
table=['# Exploratory runs and negative results','',
'Preservation inventory for the rapid short steps study. These old scores use their original definitions. Keep raw trials, incomplete work and unsuccessful comparisons separate from new validation. No row contributes a confirmed repair to the current study.','',
'| Original records | Completed pairs in table | Episode records | Archive members | Status |',
'|---|---:|---:|---:|---|']
digests={};records=[]
for phase,note in zip(('Phase4','Phase4B','Phase4C','Phase4D'),('Original screens','Supplementary runs, next pair paused','Revised stride checks, next pair paused','New fault screens and discovery model')):
    folder=root/phase
    archive=folder/(phase+'-Records.zip')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        count=len(z.namelist())
    for file in sorted(folder.rglob('*')):
        if not file.is_file() or file.is_symlink() or 'Viewer' in file.parts or file.name.startswith('.'):continue
        digests[file.relative_to(root).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    def read(s):
        return list(csv.DictReader((folder/(phase+'-'+s+'.csv')).open(encoding='utf-8-sig')))
    pairs=read('Pairs')
    eps=read('Episodes')
    if phase=='Phase4':assert len(pairs)==9
    for row in pairs:
        records.append([phase,row['case'],row['stage'],row['seed'],row.get('training_steps',row.get('steps')),'Exploratory only'])
    table.append(f'| [{phase}](../../{phase}/{phase}-Records.zip) | {len(pairs)} | {len(eps)} | {count} | {note} |')
table.extend(['','The archive checks above test decompression and CRC. The [file inventory](SHA256SUMS) covers the published files on the Mac, excluding mutable viewers and hidden files. [Pair registry](Pairs.csv). These counts omit partial pairs. Paused processes on the training computer retain additional in-memory progress until resumed, stopped or rebooted. An archive does not preserve volatile process state.',''])
target=out/'SHA256SUMS'
payload=''.join(f'{h}  {n}\n' for n,h in digests.items())
if target.exists():
    assert target.read_text()==payload
    print('Original archive inventory matches',len(digests),'files')
else:
    target.write_text(payload)
    (out/'Inventory.md').write_text('\n'.join(table))
    with (out/'Pairs.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['series','case','stage','seed','steps_per_arm','use']);w.writerows(records)
    print(*table[6:10],sep='\n')
