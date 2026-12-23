"""Package only the verified outputs and the files required to check them offline."""
from pathlib import Path
import zipfile,hashlib,shutil,sys,subprocess,tempfile,csv,json
from report13 import DEST,HERE
from collect13 import ARCHIVE,load,sha
def add_data():
    src=ARCHIVE/'results/p4e13/flight1-37401/metrics.jsonl'
    rows=[json.loads(line) for line in src.read_bytes().splitlines()]
    fields=['steps','iterations','adam_steps','elapsed','episodes','falls','length','reward','kl','entropy','policy_loss','value_loss','clip_fraction','availableGiB','rssGiB']
    with (DEST/'Phase4E13-Training.csv').open('w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
        out.writeheader()
        out.writerows(rows)
    shutil.copyfile(HERE/'src/study.json',DEST/'Protocol.json')
def package():
    add_data()
    root=HERE.parents[2]
    name=DEST/'Phase4E13-Records.zip'
    files=[ARCHIVE/'manifest.json']+[ARCHIVE/f for f in load(ARCHIVE/'manifest.json')]
    files.extend([HERE/'src'/f for f in load(ARCHIVE/'results/p4e13/locked.json')['files']])
    files.extend([HERE/r for r in ['collect13.py','report13.py','secondary13.py','../p4e12/src/heel.py','../p4e11/view/art.js','play/build.py','play/evaluations.py','play/replay.html','play/player.js','play/panel.html']])
    files.extend(DEST/n for n in ('Phase4E13-Report.md','Phase4E13-Training.csv','Phase4E13-Summary.csv','Phase4E13-Pairs.csv','Secondary-Gait-Measures.md','Secondary-Gait-Measures.csv','Replay.html','Protocol.json','Startup-Review.md','Startup-Review.csv'))
    readme="""# Walker2d · Excess flight · Phase 4E.13
Open outputs/Train5080/Phase4E13/Replay.html for the five R1 checkpoints alongside R0. Review Phase4E13-Report.md for matched comparisons. The original 2M trial, the resumed run and all unsuccessful evaluations are preserved.

To verify the archived training records and rescore 180 stored trajectories offline, use Python 3.12 and NumPy. Run these commands from the extracted folder.

    cd work/train5080/p4e13
    python3 -B collect13.py --verify-only
    python3 -B report13.py
    python3 -B secondary13.py
    python3 -B play/build.py

Verification reads numeric arrays with pickle loading disabled. The original model files and normalization states are included for provenance. Rescoring does not require opening them.

The extension uses training seed 37401. The experiment restored the original 2M R1 model, optimizer and normalization data. Random sequences and episodes restarted at 2M. The same Windows processes were suspended near step 3,651,200 and later resumed in memory. The elapsed time and cumulative speed in the raw log include the pause. The first training row records the restored model. The evaluation uses fixed snapshots at 2M intervals. R0 is a frozen 2M reference. The 8M result is exploratory. Only 10M is the prespecified extension endpoint. No additional training seeds were run.
"""
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        raw=Path(temp)/name.name
        with zipfile.ZipFile(raw,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
            z.writestr('README.md',readme)
            for f in files:
                assert f.is_file() and not f.is_symlink()
                z.write(f,f.resolve().relative_to(root).as_posix())
        with zipfile.ZipFile(raw) as z:
            assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
            z.extractall(Path(temp)/'verify')
        wd=Path(temp)/'verify/work/train5080/p4e13'
        for script in [['collect13.py','--verify-only'],['report13.py'],['secondary13.py'],['play/build.py']]:
            subprocess.run([sys.executable,'-B',*script],cwd=wd,check=True,stdout=subprocess.DEVNULL)
        for f in files:
            if f.parent==DEST:
                assert sha((Path(temp)/'verify'/f.relative_to(root)).read_bytes())==sha(f.read_bytes()), f.name
        raw.replace(name)
    name.with_suffix('.sha256').write_text(sha(name.read_bytes())+'  '+name.name+'\n')
    print('Rebuilt and verified offline',name,name.stat().st_size)
if __name__=='__main__':package()
