"""Package the immutable run with standalone offline verification and human-readable tables."""
from pathlib import Path
import json, zipfile, tempfile, subprocess, sys
from collect10 import ARCHIVE, DEST, HERE, RUN, sha, require, inventory

require(__debug__, 'Run Python without -O')
raw = json.loads((ARCHIVE/'manifest.json').read_bytes())
inventory(raw)
entries = {'archive/'+k: (ARCHIVE/k).read_bytes() for k in raw}
assert all(sha(entries['archive/'+k])==v for k,v in raw.items())
entries['archive/manifest.json'] = (ARCHIVE/'manifest.json').read_bytes()
for k in ('Report.md','Summary.csv','Pairs.csv','Checks.csv','Episodes.csv'):
    name='Phase4E10-'+k
    entries['report/'+name]=(DEST/name).read_bytes()
assert (DEST/'Protocol.json').read_bytes()==entries['archive/training/p4e10/study.json']
entries['report/Protocol.json']=(DEST/'Protocol.json').read_bytes()
for module in ['report10.py','secondary10.py','figure10.py']:
    entries[module]=(HERE/module).read_bytes()
import secondary10
secondary10.build(ARCHIVE/'results'/RUN,DEST)
subprocess.run([sys.executable,'-B',str(HERE/'figure10.py'),str(DEST)],cwd=HERE,check=True)
for name in ['Secondary-Gait-Measures.md','Phase4E10-Figure.png','Phase4E10-Figure.pdf']:
    entries['report/'+name]=(DEST/name).read_bytes()
src=(HERE/'collect10.py').read_text()
src=src[:src.index('def main():')]
src=src.replace("DEST = HERE.parents[2] / 'outputs/Train5080/Phase4E10'","DEST = HERE / 'rebuilt'").replace("SRC = HERE / 'src'",f"SRC = ARCHIVE / 'training' / {RUN!r}")
src=src[:src.index('# Only the caller')]+src[src.index('def inventory('):]
src=src[:src.index('def stage(')]+src[src.index('def same('):]
for module in ('argparse','io','subprocess','tempfile'):
    src=src.replace(f'import {module}\n','')
src+="""
if __name__=='__main__':
    sys.dont_write_bytecode=True
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        expected_digest,name=line.split('  ',1)
        file=(HERE/name).resolve()
        require(file.is_relative_to(HERE) and sha(file.read_bytes())==expected_digest,name)
    verify(ARCHIVE)
    report10.build(ARCHIVE/'results'/RUN,DEST)
    import secondary10
    secondary10.build(ARCHIVE/'results'/RUN,DEST)
    for path in (HERE/'report').iterdir():
        if path.suffix not in ('.csv','.md'): continue
        require((DEST/path.name).read_bytes()==path.read_bytes(), 'Rebuilt file differs from '+path.name)
    print('Rebuilt tables and report in',DEST)
"""
entries['verify.py']=src.encode()
entries['README.md']=b"""# Phase 4E.10 | Walker2d heel lowering

Open report/Phase4E10-Report.md first. The primary comparison uses 20 fresh held-out starts (510000-510019) on the source and the +10M H policy. H rewards lowering the heel under load. U controls for continued training with the original reward. The +2M to +10M comparison within each branch measures change during this extension. Both branches share training seed 47401.

Added steps count from the Phase 4E.7 C policy at 8M. The two +2M checkpoints are the separate Phase 4E.9 endpoints. Each arm resumed its policy, optimizer and normalization statistics and trained for another 8M steps. Both started new episodes and reset their random streams. Exact equivalence to uninterrupted training is untested.

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 and NumPy installed. This verifies the file inventory, checks optimizer history, recomputes scores from recorded trajectories and regenerates the report in rebuilt/. Each rebuilt table and the report must match the packaged copy. Verification uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

The report folder also includes Secondary-Gait-Measures.md and the results figure in PDF and PNG. The verifier rebuilds the tables and supplement. To plot the corresponding figure separately, install matplotlib and run python3 -B figure10.py rebuilt in this folder after verification.

## Contents

- archive/training/p4e10/study.json records the experimental design. The earlier detector rules file includes legacy study text. Only its inherited detector settings are used.
- archive/results/p4e10/diagnostics stores 320 trajectories in 16 sets, with starts and per-episode scores. Development starts (481000-481019) cover +0, +2M, +4M, +6M, +8M and +10M. The five held-out sets have the -hold label and cover +0, +2M and +10M. The +0 source evaluation is shared within each split.
- archive/checkpoints/p4e10 contains each branch's own +2M policy and normalizer, plus snapshots at +4M, +6M, +8M and +10M. The shared +0 model is referenced by digest in study.json and is outside this archive.
- archive/results/p4e10/heel0-47401 is U. The corresponding heel1-47401 directory is H. Each includes preview clips, 1,253 metric rows (the restored state and 1,252 further iterations) and a final reload test.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
"""
entries['SHA256SUMS']=''.join(f'{sha(v)}  {k}\n' for k,v in sorted(entries.items())).encode()
path=DEST/'Phase4E10-Records.zip'
with tempfile.TemporaryDirectory(dir=HERE) as tmp:
    root=Path(tmp)
    zfile=root/path.name
    with zipfile.ZipFile(zfile,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for k,data in sorted(entries.items()):
            z.writestr(k,data)
    with zipfile.ZipFile(zfile) as z:
        assert all(z.read(k)==v for k,v in entries.items())
        z.extractall(root)
    subprocess.run([sys.executable,'-B','verify.py'],cwd=root,check=True)
    for f in (root/'rebuilt').iterdir():
        assert f.read_bytes()==entries['report/'+f.name],f
    zfile.replace(path)
path.with_suffix('.sha256').write_text(sha(path.read_bytes())+'  '+path.name+'\n')
print('Rebuilt and verified package',path.name,len(entries),path.stat().st_size)
