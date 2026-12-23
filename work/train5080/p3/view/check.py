"""Local-only smoke test. Reads real paired evaluation clips as fixtures."""
from pathlib import Path
import json,re,subprocess,tempfile
from build import build,build_live,manifest
here=Path(__file__).resolve().parent
folder=here.parents[3]/'outputs/Train5080/AB/player/data'
with tempfile.TemporaryDirectory(dir=here) as td:
 root=Path(td)
 check={}
 for seed,steps in [(101,[0,505600,1004800,2000000]),(302,[0,505600,1004800])]:
    for k in 'ab':
        a=root/f'p3{k}{seed}'
        a.mkdir()
        for n in steps:
            if seed==302 and k=='b' and n==1004800:continue
            blob=json.loads((folder/f'clip-{n}.json').read_bytes())[k.upper()]
            (a/f'clip-{n}.json').write_text(json.dumps(blob))
    check[seed]=steps if seed==101 else steps[:-1]
 (root/'p3a303').mkdir()
 m=manifest(root)
 assert m['pairs']==[{'seed':k,'steps':v} for k,v in check.items()]
 print(m)
 (root/'manifest.json').write_text(json.dumps(m))
 for path in (build(root,root/'archive.html'),build_live(root/'index.html')):
    html=path.read_text()
    assert not re.search('[一-龥]',html)
    assert html.count('<script')==3 and '__ART__' not in html and '__BUNDLE__' not in html
    a,art,code=re.findall('<script[^>]*>(.*?)</script>',html,re.S)
    (root/'bundle.json').write_text(a)
    (root/'art.js').write_text(art)
    (root/'code.js').write_text(code)
    subprocess.run(['node','--check','code.js'],cwd=root,check=True)
    subprocess.run(['node','--check','art.js'],cwd=root,check=True)
    subprocess.run(['node',str(here/'check.js')],cwd=root,check=True)
 original=root/'p3b101/clip-505600.json'
 blob=json.loads(original.read_text())
 blob['seed']+=1
 original.write_text(json.dumps(blob))
 try:build(root,root/'bad.html')
 except ValueError as exc:print('Rejected mismatched clip',exc)
 else:raise ValueError('Accepted mismatched clip')
