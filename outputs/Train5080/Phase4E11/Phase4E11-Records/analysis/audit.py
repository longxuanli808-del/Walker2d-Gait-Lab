"""Replay saved reward components on trusted local archives. Write JSON to stdout."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True

import argparse
args = argparse.ArgumentParser(description='Use two trusted previous archives on this computer.')
args.add_argument('recent',type=Path,help='Extracted Phase 4E.10 archive directory')
args.add_argument('earlier',type=Path,help='Extracted Phase 4E.7 archive directory')
options = args.parse_args()
RECENT = options.recent.resolve(strict=True)
EARLIER = options.earlier.resolve(strict=True)

p=RECENT
def safe(path):
    ref=path.relative_to(RECENT)
    base=EARLIER if ref.parts[:2]==('results','p4e07') else RECENT
    local=(base/ref).resolve()
    if not local.is_relative_to(base):
        raise ValueError('Escaping archive path')
    return local

import numpy as np, gymnasium as gym, types
from collections import Counter
old=safe(p/'training/p4e10')
sys.path.insert(0,str(old))
cfg=json.loads(safe(p/'results/p4e10/heel1-47401/config.json').read_bytes())
def get(name):
    raw=safe(old/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==cfg['files'][name]
    return raw.decode('utf8')
ref=get('reference.py')
ref=ref.replace('        return obs,float(reward),term,trunc,info', '''
        info['parts']=dict(native=raw-speed,tracking=tracking,upright=-upright,instability=-instability,
                            alternation=self.pulse,airborne=-airborne,other_motion=motion-self.pulse+airborne,core=reward)
        return obs,float(reward),term,trunc,info''')
mod=types.ModuleType('ref_trace')
sys.modules['ref_trace']=mod
exec(compile(ref,'audit_base','exec'),mod.__dict__)
t=get('gait_reward.py').replace('from reference import','from ref_trace import').replace('        count=0','        count=0\n        info["contacts"]=[]').replace('            delta+=credit','            info["contacts"].append((h,self.age[j],self.low[j],progress))\n            delta+=credit')
tracer=types.ModuleType('tracer')
exec(compile(t,'audit_heel','exec'),tracer.__dict__)
audit={}
for label,run0,tag in [('H2','p4e10','heel1-2000000S'),('H10','p4e10','heel1-10000000S'),('U10','p4e10','heel0-10000000S'),('B6','p4e07','cadence0-6M')]:
    src=safe(p/'results'/run0/'diagnostics'/('s47401-'+tag))
    doc=json.loads(safe(src.with_suffix('.json')).read_bytes())
    data=safe(src.with_suffix('.npz'))
    assert hashlib.sha256(data.read_bytes()).hexdigest()==doc['sha256']
    scored=json.loads(safe(src.with_suffix('.scores.json')).read_bytes())['episodes']
    totals=Counter()
    ids=[]
    heights=[]
    with np.load(data,allow_pickle=False) as z,tracer.Walk(gym.make('Walker2d-v5'),'heel1') as env:
        for rec in scored:
            if not rec['gait']:continue
            start=rec['start']
            ids.append(start)
            env.reset(seed=start)
            a=z['a'+str(start)]
            pos=z['p'+str(start)]
            assert len(a)==1000
            for i,act in enumerate(a):
                obs,r,term,trunc,info=env.step(act)
                assert np.array_equal(env.g.data.qpos.astype(np.float32),pos[i+1]),(label,start,i)
                if i<125:continue
                parts=info['parts'];contacts=info['contacts']
                assert abs(sum(v for k,v in parts.items() if k!='core')-parts['core'])<1e-8
                totals.update(parts)
                totals['total']+=r
                totals['heel']+=r-parts['core']
                totals['ticks']+=1
                totals['no_load']+=int(not contacts)
                for h,j,lo,v in contacts:
                    totals['loaded']+=1
                    totals['tapered']+=int(j>16)
                    totals['zero_weight']+=int(j>=28)
                    totals['below2']+=int(h<=.02)
                    totals['sustained']+=int(h<=.02 and lo)
                    totals['bonus']+=int(h<=.02 and lo and j<28 and v>0)
                    heights.append(h*100)
    assert totals['ticks']==len(ids)*875
    means={k:float(totals[k])/totals['ticks'] for k in [*parts,'heel','total']}
    audit[label]=dict(starts=ids,means=means,counts={k:int(totals[k]) for k in ['ticks','loaded','no_load','tapered','zero_weight','below2','sustained','bonus']},percentiles_cm=np.percentile(heights,[0,1,5,25,50,75,95,100]).tolist(),sha256=doc['sha256'])
print(json.dumps(audit,allow_nan=False))
