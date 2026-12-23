"""Include supplemental data only after the primary archive has been verified."""
from pathlib import Path
import tempfile,zipfile,subprocess,sys,hashlib,os
home=Path(__file__).resolve().parent
out=home.parents[2]/'outputs/Train5080/Phase4E5'
archive=out/'Phase4E5-Records.zip'
tmp=out/'bundle-pending.zip'
note="""# Phase 4E.5 | Walker2d baseline study

Extract the archive, open its root directory, and run `python3 -B reproduce.py` with NumPy available. This checks the manifest and reconstructs the numerical results and offline trial browser from physics traces without reading executable policy objects. The main entry point for the results is `report/Trial-view.html`.

Each training seed contributes a pair of fits with the same R0 reward. Storage slot cadence0 is A (KL stop off), cadence1 is B (KL stop on). Both use the cadence0 reward. Reference traces were collected in Phase 4E.4. The shared starts under supplement are a separate diagnostic. Only the original primary starts determine the screening result. The same fit measured on multiple starts is a single training replicate.
"""
with zipfile.ZipFile(archive) as prior,zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    data={k:prior.read(k) for k in prior.namelist() if k!='SHA256SUMS'}
    for k in ('onset.py','summary_page.py','compare_checkpoints.py','reproduce.py'):
        data[k]=(home/k).read_bytes()
    for k in ('Design.json','Traces.zip'):
        data['supplement/'+k]=(out/'Checkpoint-diagnostic'/k).read_bytes()
    data['README.md']=note.encode()
    manifest=''
    for k,content in sorted(data.items()):
        assert not Path(k).is_absolute() and '..' not in Path(k).parts
        z.writestr(k,content)
        manifest+=hashlib.sha256(content).hexdigest()+'  '+k+'\n'
    z.writestr('SHA256SUMS',manifest)
with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(tmp) as z:
    assert z.testzip() is None
    z.extractall(td)
    subprocess.run([sys.executable,'-B','reproduce.py'],cwd=td,check=True)
    r=Path(td)/'report'
    files=[f.relative_to(r) for f in r.rglob('*') if f.is_file()]
    for key in files:
        assert (r/key).read_bytes()==(out/key).read_bytes(),key
    print('Roundtrip verified:',len(data),'members,',len(files),'outputs')
os.replace(tmp,archive)
