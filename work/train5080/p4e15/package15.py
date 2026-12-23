"""Build and independently test a self-contained Plan A data bundle."""
import csv,hashlib,json,shutil,subprocess,sys,tempfile,zipfile
from statistics import mean
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DEST=ROOT/'outputs/Train5080/Phase4E15'
TAGS=('p4e14','p4e15')
OUTPUTS=['Phase4E15-'+f for f in ['Report.md','Summary.csv','Pairs.csv','Trials.csv','Training.csv','Training-Intervals.csv','Figure.png']]+['Protocol.json','Replay.html']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def training():
    fields='arm steps iterations adam_steps lr elapsed episodes falls length reward kl entropy policy_loss value_loss clip_fraction availableGiB rssGiB'.split()
    sets=[]
    for i,tag in enumerate(TAGS):
        parent=HERE.parent/tag/'archive/results'/tag/'flight0-37401'
        rate=json.loads((parent/'config.json').read_bytes())['lr']
        rows=[json.loads(line) for line in (parent/'metrics.jsonl').read_bytes().splitlines()]
        rows=[r for r in rows if r['steps']>=6000000]
        assert len(rows)==627 and rows[-1]['steps']==10_000_000 and rows[-1]['adam_steps']==390650
        for r in rows:
            assert r.get('lr',rate)==rate
            r.update(arm=['Historical','Plan A'][i],lr=rate)
        sets.append(rows)
    for a,b in zip(*sets):
        assert all(a[f]==b[f] for f in ['steps','iterations','adam_steps'])
    with (DEST/'Phase4E15-Training.csv').open('w',encoding='utf-8',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore')
        writer.writeheader()
        for r in sets: writer.writerows(r)
    intervals=[]
    for start,end in ((6000000,8000000),(8000000,10000000)):
        for group in sets:
            window=[k for k in group if start<=k['steps']<=end]
            first,last=window[0],window[-1]
            assert len(window)==314 and first['steps']==start and last['steps']==end
            episodes=last['episodes']-first['episodes']
            falls=last['falls']-first['falls']
            intervals.append(dict(arm=last['arm'],start_step=start,end_step=end,learning_rate=last['lr'],
              train_episodes=episodes,early_endings=falls,early_fraction=falls/episodes,
              **{'mean_'+key:mean(x[key] for x in window[1:]) for key in ('reward','kl','clip_fraction','std')},
              adam_updates=last['adam_steps']-first['adam_steps']))
    with (DEST/'Phase4E15-Training-Intervals.csv').open('w',encoding='utf-8',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(intervals[0]))
        writer.writeheader()
        writer.writerows(intervals)
    shutil.copyfile(HERE/'src/study.json',DEST/'Protocol.json')
def files():
    for tag in TAGS:
        base=HERE.parent/tag/'archive'
        manifest=base/'manifest.json'
        yield manifest
        for path,digest in sorted(json.loads(manifest.read_bytes()).items()):
            f=base/path
            assert f.resolve().is_relative_to(base) and sha(f)==digest,path
            yield f
    for f in sorted((HERE/'src').iterdir()):
        if f.suffix in ('.py','.json'):yield f
    for f in ('collect15.py','report15.py','package15.py','../p4e12/src/heel.py','../p4e11/view/art.js',
              'play/build.py','play/evaluations.py','play/replay.html','play/player.js','play/panel.html'):
        yield HERE/f
    for f in OUTPUTS:yield DEST/f
README="""# Walker2d · Excess flight · Phase 4E.15 · R0 learning-rate pilot

Open outputs/Train5080/Phase4E15/Replay.html locally in a web browser. Pick 6M for the common starting model and 8M or 10M for side-by-side motion. Preview seed 406000 is separate from the evaluation starts. See Phase4E15-Report.md for all eligibility criteria and empirical results.

Plan A used the original R0 reward, the 6M policy, value estimator, Adam state and normalization statistics from 4E.14. It reduced the learning rate from 0.0003 to 0.0001 for the remaining 4M steps. The archived 6M checkpoint is identical to the original. The first Plan A row records the learning rate configured for the next update. Training intervals, falls, and episode counters are cumulative within each source run. The historical run continued through 6M without an interruption there. Plan A restarted episodes and random streams at 6M. This comparison cannot establish the effect of learning rate alone.

Training seed 37401. The primary endpoint uses 10M steps and the original 20 held-out evaluation starts. The results for those starts were already known for 4E.14. The other 20 endpoint starts are a separate descriptive check. The 220 Plan A records plus 80 historical records include repeated starts. Only one training seed was used.

The training intervals file summarizes stochastic training rollouts separately from deterministic evaluations. It assigns completed episodes and early endings to the interval in which they ended. Each mean uses all 313 PPO iterations in that two-million-step interval with equal weight.

## Rebuild offline

Use Python 3 with NumPy and Matplotlib. Run from the extracted directory.

    cd work/train5080/p4e15
    python3 -B collect15.py --verify-only
    python3 -B report15.py
    python3 -B play/build.py
    python3 -B package15.py --training-only

The verification and reporting tools read numeric arrays, archive hashes and JSON metadata. They do not deserialize policies or normalization files. No remote access or training is needed.
"""
def package():
    training()
    target=DEST/'Phase4E15-Records.zip'
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        tmp=Path(temp)/target.name
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
            z.writestr('README.md',README)
            for f in files():
                assert f.is_file() and not f.is_symlink()
                z.write(f,f.resolve().relative_to(ROOT).as_posix())
        check=Path(temp)/'check'
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
            z.extractall(check)
        wd=check/HERE.relative_to(ROOT)
        out=check/DEST.relative_to(ROOT)
        for f in OUTPUTS:(out/f).unlink()
        for cmd in (['collect15.py','--verify-only'],['report15.py'],['play/build.py'],['package15.py','--training-only']):
            print('Rebuilding',cmd,flush=True)
            subprocess.run([sys.executable,'-B',*cmd],cwd=wd,check=True,stdout=subprocess.DEVNULL)
        for f in OUTPUTS:
            if f.endswith('.pdf'):
                assert (out/f).read_bytes().startswith(b'%PDF-')
            else:assert sha(out/f)==sha(DEST/f),f
        tmp.replace(target)
    digest=sha(target)
    target.with_suffix('.sha256').write_text(digest+'  '+target.name+'\n',encoding='utf8')
    print('Rebuilt all tables, figure and replay offline.',target.name,target.stat().st_size,digest)
if __name__=='__main__':
    if sys.argv[1:]==['--training-only']:training()
    else:package()
