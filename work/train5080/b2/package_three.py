import json,base64,tarfile,io,hashlib,urllib.request
from pathlib import Path
folder=Path(__file__).resolve().parent/'three'
folder.mkdir(exist_ok=True)
def download(url):
    with urllib.request.urlopen(url,timeout=30) as r:
        return r.read(25000000)
d=json.loads(download("https://registry.npmjs.org/three/0.160.0"))
assert d['name']=='three' and d['version']=='0.160.0'
data=download('https://registry.npmjs.org/three/-/three-0.160.0.tgz')
assert "sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()==d['dist']['integrity']
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
    for k,n in [('package/build/three.min.js','three.min.js'),('package/LICENSE','LICENSE')]:
        (folder/n).write_bytes(t.extractfile(k).read())
print(d['dist']['integrity'])
