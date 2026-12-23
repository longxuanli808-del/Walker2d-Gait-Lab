from pathlib import Path
import hashlib,json,sys,subprocess
here=Path(__file__).resolve().parent
src=here/'src'
out=here.parents[2]/'outputs/Train5080/Phase6-Rapid-EF'
sys.path.insert(0,str(here.parent/'p6check'))
from link import head as old,upload,remote
head=old.replace("key='p6check'","key='p6rapidef'")
assert "key='p6rapidef'" in head
def ship(files):
    payload=upload(files).replace("key='p6check'","key='p6rapidef'")
    payload=payload.replace('for name,(digest,s) in items.items():',"""assert not c.exists() or not any(c.iterdir())
prior=read(b/'manifest.json') if (b/'manifest.json').exists() else {}
for name,(digest,s) in items.items():""")
    return payload.replace('    assert sha(dst)==digest',"""    if sha(dst)!=digest:
        assert name=='manifest.json' or sha(dst)==prior.get(name)
        dst.write_bytes(raw)
    assert sha(dst)==digest""")
def digest(data):
    return hashlib.sha256(data).hexdigest()
