"""Prepare a separate development replication. No mutations to the earlier study."""
from pathlib import Path
import json,sys
here=Path(__file__).resolve().parents[1]
num=int(sys.argv[1])
assert num in range(2,5)
work=here.with_name('p4e'+str(num))
work.mkdir()
files='deploye.py receive.py fetche.py verify_export.py rebuild.py test_measures.py build_viewer.py viewer_win.py test_viewer.py preflight.py'.split()
files+=['view/'+p.name for p in (here/'view').iterdir() if p.is_file()]
files+=['src/'+p.name for p in (here/'src').iterdir() if p.is_file()]
prefix=10000*(num-1)
for key in files:
    src=here/key
    dest=work/key
    dest.parent.mkdir(exist_ok=True)
    s=src.read_text()
    if not key.endswith("art.js"):
        s=s.replace('p4e01','p4e0'+str(num)).replace('Phase4E','Phase4E'+str(num)).replace('Phase 4E','Phase 4E.'+str(num)).replace('8770',str(8769+num))
        for seed in [17401,18401,19401,20401,410000,411000,412000,413000,401000]:
            s=s.replace(str(seed),str(seed+prefix))
    if key=='src/monitor.py':
        s=s.replace('4E.'+str(num)+'  ','4E.'+str(num)+'  ')
    if key=='src/train.py':
        s=s.replace('    from vec import make_vec','    from vec import make_vec\n    from bilateral import TwinPolicy,PooledStats')
        s=s.replace('    proc=psutil.Process()', '    vec.obs_rms=PooledStats(shape=(17,))\n    proc=psutil.Process()')
        s=s.replace("CPUWalker('MlpPolicy',vec","CPUWalker(TwinPolicy,vec").replace('mlp=[64,64],','policy="TwinPolicy",feature_stats="pooled",mlp=[64,64],')
    if key=='src/study.json':
        x=json.loads(s)
        x['method_change']='Use the same bilateral actor, critic and pooled input statistics in both arms. Exchanging the two leg input blocks exchanges the action means. No forced timing, clock, demonstration, or scripted control. Compared with p4e01, only the paired model architecture and pooling changed in addition to using new seeds. No pooling across studies.'
        x['training']+=' Deterministic actions use the same network symmetrization in training and evaluation.'
        s=json.dumps(x,indent=2)+'\n'
    if key=='preflight.py':
        s=s.replace('Pair 9 regression confirmed for all three cases','Pair 9 negative control confirmed')
    dest.write_text(s)
(work/'src/bilateral.py').write_bytes((here/'candidate/bilateral.py').read_bytes())

