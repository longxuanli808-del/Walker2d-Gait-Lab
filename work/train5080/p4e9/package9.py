"""Package the immutable run with standalone offline verification and human-readable tables."""
from pathlib import Path
import hashlib, json, zipfile, tempfile, subprocess, sys
from collect9 import ARCHIVE, DEST, HERE, RUN, sha

raw = json.loads((ARCHIVE/'manifest.json').read_bytes())
entries = {'archive/'+k: (ARCHIVE/k).read_bytes() for k in raw}
assert all(sha(entries['archive/'+k])==v for k,v in raw.items())
entries['archive/manifest.json'] = (ARCHIVE/'manifest.json').read_bytes()
for k in ('Report.md','Summary.csv','Pairs.csv','Checks.csv','Episodes.csv'):
    name='Phase4E9-'+k
    entries['report/'+name]=(DEST/name).read_bytes()
assert (DEST/'Protocol.json').read_bytes()==entries['archive/training/p4e09/study.json']
entries['report/Protocol.json']=(DEST/'Protocol.json').read_bytes()
entries['report9.py']=(HERE/'report9.py').read_bytes()
src=(HERE/'collect9.py').read_text()
src=src[:src.index('def main():')]
src=src.replace("DEST = HERE.parents[2] / 'outputs/Train5080/Phase4E9'","DEST = HERE / 'rebuilt'").replace("SRC = HERE / 'src'","SRC = ARCHIVE / 'training' / RUN").replace("SRC = ARCHIVE / 'training' / RUN","SRC = ARCHIVE / 'training' / 'p4e09'")
src=src[:src.index('# Only the caller')]+src[src.index('def inventory('):]
src+="""
if __name__=='__main__':
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        expected_digest,name=line.split('  ',1)
        file=(HERE/name).resolve()
        require(file.is_relative_to(HERE) and sha(file.read_bytes())==expected_digest,name)
    verify(ARCHIVE)
    report9.build(ARCHIVE/'results'/RUN,DEST)
    print('Rebuilt tables and report in',DEST)
"""
entries['verify.py']=src.encode()
entries['README.md']=b"""# Phase 4E.9 | Walker2d heel lowering

Open report/Phase4E9-Report.md first. The primary comparison uses 20 new initial states (492000-492019) on the source and the +2M H policy. H rewards lowering the heel under load. U controls for continuing training at the same lower learning rate. The training seed is shared across arms. Files under archive/ preserve the original records.

## Rebuild the results

After extraction, run python3 -B verify.py with Python 3.12 and NumPy installed. This verifies the file inventory, recomputes scores from raw arrays, and regenerates the report in rebuilt/. It uses no network and does not deserialize trained models. The recorded simulation and training dependencies are in archive/requirements-lock.txt.

## Contents

- archive/training/p4e09/study.json records the experimental design. The earlier detector rules file includes legacy study text. Only its inherited detector settings are used.
- archive/results/p4e09/diagnostics stores raw simulation trajectories, starts and per-episode scores. Files ending in -hold are the separate endpoint evaluations. The +0 source diagnostic is shared.
- archive/checkpoints/p4e09 contains two branches, each with a copy of the same +0 source policy and normalizer and four later snapshots. The original source is Phase 4E.7 C at 8M.
- archive/results/p4e09/heel0-47401 is U. The corresponding heel1-47401 directory is H. Each includes preview clips, 313 optimization iterations plus the initial state, and the final reload test.
- SHA256SUMS covers all packaged files except itself. The outer archive digest is provided separately.
"""
entries['SHA256SUMS']=''.join(f'{sha(v)}  {k}\n' for k,v in sorted(entries.items())).encode()
path=DEST/'Phase4E9-Records.zip'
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
