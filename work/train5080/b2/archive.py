import json
from pathlib import Path
wd=Path(__file__).resolve().parent
out=wd.parents[2]/'outputs/Train5080/B2'
d=out/'player/data'
state=json.loads((d/'state.json').read_text('utf8'))
assert state['status']=='done'
clips={k:json.loads((d/f'clip-{k}.json').read_text()) for k in state['clips']}
def embed(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
def make2d():
    src=(out/'player/index.html').read_text()
    art=(out/'player/art.js').read_text()
    data=embed(dict(state=state,clips=clips))
    shell='<script>window.B2_ARCHIVE='+data+';</script>\n<script>'+art+'</script>'
    assert '<script src="art.js"></script>' in src
    html=src.replace('<script src="art.js"></script>',shell)
    (out/'B2-Replay.html').write_text(html,encoding='utf8')
def make3d():
    src=(wd/'player/preview.html').read_text()
    three=(wd/'three/three.min.js').read_text()
    license=(wd/'three/LICENSE').read_text()
    art=(wd/'player/model3d.js').read_text()
    data=embed({k:clips[k] for k in state['milestones']})
    assert '</script' not in (art+three).lower()
    src=src.replace('/*THREE_LIBRARY*/','/*'+license+'*/\n'+three+'\n').replace('/*MODEL*/',art).replace('/*TRAJECTORIES*/',data)
    (out/'B2-3D.html').write_text(src,encoding='utf8')
if __name__=='__main__':
    make2d()
    if (wd/'player/model3d.js').exists() and (wd/'player/preview.html').exists():make3d()
