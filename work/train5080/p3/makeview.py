from fetch import res,dest,here
from view.build import build
import subprocess,json,re
vp=build(res,dest/'Phase3-Replay.html')
temp=here/'view-check'
temp.mkdir(exist_ok=True)
text=vp.read_text()
assert not re.search(r'[\u4e00-\u9fff]',text)
bundle,art,code=re.findall('<script[^>]*>(.*?)</script>',text,re.S)
pairs=json.loads(bundle)['pairs']
assert [v['seed'] for v in pairs]==[101,302] and all(len(v['steps'])==58 for v in pairs)
(temp/'bundle.json').write_text(bundle)
(temp/'art.js').write_text(art)
(temp/'code.js').write_text(code)
t=(here/'view/check.js').read_text().replace('302,505600','302,10000000').replace('101,505600','101,10000000').replace('101,2000000','101,10000000').replace('el.step.options.length,2','el.step.options.length,58')
t=t.replace('for(const entry of el.step.options){','for(const currentSeed of [302,101]){\n el.seed.value=String(currentSeed);el.seed.onchange();await wait();\n for(const entry of el.step.options){').replace('confirm(101,entry.key);','confirm(currentSeed,entry.key);').replace(' for(const m of [',' }\n for(const m of [')
(temp/'test.js').write_text(t)
node=here.parent/'b2/export/runtime/bin/node'
for x in (['--check','art.js'],['--check','code.js'],['test.js']):subprocess.run([str(node),*x],cwd=temp,check=True)
cmd=dest.parent/'Watch-Phase3.command'
cmd.write_text('#!/bin/zsh\nset -eu\nexec /usr/bin/open "$'+'{0:A:h}/Phase3/Phase3-Replay.html"\n')
cmd.chmod(0o700)
print('Offline HTML built',vp.stat().st_size)

