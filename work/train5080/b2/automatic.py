import sys,time,json,subprocess
from pathlib import Path
b=Path(__file__).resolve().parent
o=b.parents[2]/'outputs/Train5080/B2'
d=o/'player/data'
t0=time.monotonic()
last=[]
while time.monotonic()-t0<720:
    st=json.loads((d/'state.json').read_text(encoding='utf8'))
    ready=[k for k in st.get('milestones',[]) if k in st['clips'] and (d/f'clip-{k}.json').exists()]
    if ready!=last:
        print(st['status'],st['steps'],ready,flush=True)
        subprocess.run([sys.executable,str(b/'export/movies.py'),'--input',str(d),'--art',str(o/'player/art.js'),'--output',str(o/'videos')],check=True)
        last=ready
    if st['status'] in ('done','failed'):
        print('end',st['status'])
        break
    time.sleep(2)
