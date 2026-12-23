"""Round-trip the user-facing archive in a clean directory."""
from pathlib import Path
import hashlib,tempfile,zipfile,subprocess,sys
dest=Path(__file__).resolve().parents[3]/'outputs'/'Train5080'/'Phase4D'
with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(dest/'Phase4D-Records.zip') as z:
    d=Path(td)
    assert z.testzip() is None
    assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
    z.extractall(d)
    hashes=(d/'SHA256SUMS').read_text().splitlines()
    for line in hashes:
        h,n=line.split('  ',1)
        assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
    print('Archive members verified',len(hashes))
    for args in [['test_measures.py'],['phase5/test_phase5.py'],['rebuild.py','results/p4d01','report','phase5_output']]:
        subprocess.run([sys.executable,'-B',*args],cwd=d,check=True)
    for f in (d/'report').iterdir():
        assert f.read_bytes()==(dest/f.name).read_bytes(),f
    assert (d/'phase5_output/Eligibility.json').read_bytes()==(dest.parent/'Phase5/Eligibility.json').read_bytes()
    print('Recomputed reports, per-trial scores and Phase 5 eligibility match.')

