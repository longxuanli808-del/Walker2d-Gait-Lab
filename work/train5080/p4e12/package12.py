"""Package the immutable run with standalone offline verification and human-readable tables."""
from pathlib import Path
import ast, json, zipfile, tempfile, subprocess, sys
from collect12 import ARCHIVE, DEST, HERE, RUN, sha, require, inventory

require(__debug__, 'Run Python without -O')
raw = json.loads((ARCHIVE/'manifest.json').read_bytes())
inventory(raw)
entries = {'archive/'+k: (ARCHIVE/k).read_bytes() for k in raw}
assert all(sha(entries['archive/'+k])==v for k,v in raw.items())
entries['archive/manifest.json'] = (ARCHIVE/'manifest.json').read_bytes()
for k in ('Report.md','Summary.csv','Pairs.csv','Triples.csv','Training.csv','Checks.csv','Episodes.csv'):
    name='Phase4E12-'+k
    entries['report/'+name]=(DEST/name).read_bytes()
assert (DEST/'Protocol.json').read_bytes()==entries['archive/training/p4e12/study.json']
entries['report/Protocol.json']=(DEST/'Protocol.json').read_bytes()
entries['analysis/Protocol.json']=entries['report/Protocol.json']
for module in ['report12.py','secondary12.py','figure12.py','posture12.py']:
    entries[module]=(HERE/module).read_bytes()
import secondary12
secondary12.build(ARCHIVE/'results'/RUN,DEST)
import posture12
posture12.build(ARCHIVE/'results'/RUN,DEST)
subprocess.run([sys.executable,'-B',str(HERE/'figure12.py'),str(DEST)],cwd=HERE,check=True)
for name in ['Phase4E12-Posture.md','Secondary-Gait-Measures.md','Phase4E12-Figure.png','Phase4E12-Figure.pdf']:
    entries['report/'+name]=(DEST/name).read_bytes()
src=(HERE/'collect12.py').read_text()
src=src[:src.index('def main():')]
src=src.replace("DEST = HERE.parents[2] / 'outputs/Train5080/Phase4E12'","DEST = HERE / 'rebuilt'").replace("SRC = HERE / 'src'",f"SRC = ARCHIVE / 'training' / {RUN!r}")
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
    report12.build(ARCHIVE/'results'/RUN,DEST)
    import secondary12
    secondary12.build(ARCHIVE/'results'/RUN,DEST)
    import posture12
    posture12.build(ARCHIVE/'results'/RUN,DEST)
    for path in (HERE/'report').iterdir():
        if path.suffix not in ('.csv','.md'): continue
        require((DEST/path.name).read_bytes()==path.read_bytes(), 'Rebuilt file differs from '+path.name)
    print('Rebuilt tables and report in',DEST)
"""
entries['verify.py']=src.encode()
entries['README.md']=b"""# Phase 4E.12 | Walker2d heel lowering

Open report/Phase4E12-Report.md first. This is exploratory recovery from a previously unstable model. The V3 source at +18M passed 13/20 development starts before the new training, below the qualifying minimum of 16. No thresholds were relaxed. Each branch continued from the same saved V3 network, optimizer and normalization statistics from Phase 4E.11. Both reset episodes and random streams to matched seeds. Exact equivalence to uninterrupted training is untested.

H reuses the H reward on the V3 policy. V4 combines changes to startup stability and weight-bearing posture. The study does not include a continued unchanged V3 arm or isolate either change. Training used one seed (47401). Step counts are relative to C at 8M. Both arms continued for another 8M after +18M. Both arms and the shared snapshot were evaluated at 20 fresh starts (540000 to 540019).

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 or later and NumPy installed. This verifies the file inventory, checks optimizer history, recomputes scores from recorded trajectories and regenerates the report in rebuilt/. Each rebuilt table and the report must match the packaged copy. Verification uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

The report folder also includes Secondary-Gait-Measures.md and the results figure in PDF and PNG. The verifier rebuilds the tables and supplement. To plot the corresponding figure separately, install matplotlib and run python3 -B figure12.py rebuilt in this folder after verification.

The posture supplement tests whether the torso was low enough to permit a two-sample heel lowering event and separately measures startup contact.

## Contents

- archive/training/p4e12/study.json records the experimental design. The earlier detector rules file is for inherited detector settings.
- archive/results/p4e12/diagnostics contains 240 trajectories and their scores. There are nine development sets covering five saved steps and three held-out sets (the shared snapshot and the two endpoints).
- archive/checkpoints/p4e12 contains the shared V3 policy and normalizer at +18M and snapshots at +20M, +22M, +24M and +26M.
- archive/results/p4e12/heel0-47401 is H. The heel1-47401 directory is V4. Both include 84 preview clips starting at 483000, 1,253 metric rows (the restored state and 1,252 further iterations) and a final reload test. The previews illustrate the training trajectory. They are separate from the evaluation trials.
- analysis/Protocol.json reproduces the protocol used on the host.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
"""
entries['SHA256SUMS']=''.join(f'{sha(v)}  {k}\n' for k,v in sorted(entries.items())).encode()
path=DEST/'Phase4E12-Records.zip'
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
