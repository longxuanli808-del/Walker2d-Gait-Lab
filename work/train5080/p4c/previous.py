from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,'src')
import protocol
d=Path('../p4/archive/results/p4walk01')
for i,(stage,case,seed) in enumerate(json.loads((d/'locked.json').read_bytes())['plan'],1):
 for a in '01':
    f=next((d/'diagnostics').glob(f's{seed}-{case}{a}-*.npz'))
    rows=json.loads(f.with_suffix('.scores.json').read_bytes())['episodes']
    with np.load(f,allow_pickle=False) as z:
        for x in rows:
            protocol.inspect_walk(x,z['p'+str(x['start'])],z['f'+str(x['start'])])
    print(i,case,a,'full,old,R100,L100,lead,sym,clear,stride,rate,load,new',
    [sum(bool(x.get(k)) for x in rows) for k in ['full','legacy_gait']]+[sum(x.get(k)==1 for x in rows) for k in ['right_ahead','left_ahead']]+[sum(bool(x.get(k)) for x in rows) for k in ['lead_ok','symmetry_ok','clearance_ok','stride_ok','rate_ok','load_ok','gait']])
