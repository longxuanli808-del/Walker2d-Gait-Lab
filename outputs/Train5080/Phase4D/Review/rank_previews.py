"""Prioritize replays for detector calibration. Display-only data cannot qualify a policy."""
from pathlib import Path
import csv, hashlib, json
import numpy as np

out=Path(__file__).resolve().parent
root=out.parents[3]/'work'/'local_runner'/'p3'/'archive'
src=root/'results'/'p3gait01'
saved=root/'checkpoints'/'p3gait01'


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def runs(v):
    d=np.diff(np.r_[0,v.astype(np.int8),0])
    return list(zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)))


def sample(d, info):
    n=info['steps']
    f=d/f'clip-{n}.json'
    for key,suffix in [('model','zip'),('norm','pkl')]:
        assert digest(saved/d.name/f'step-{n}.{suffix}')==info[key]
    clip=json.loads(f.read_bytes())
    assert clip['seed']==84000 and clip['steps']==n and clip['fps']==25 and len(clip['frames'])==200
    a=dict(policy=d.name,steps=n,display_episodes=clip['episodes'],clip_sha256=digest(f))
    if clip['episodes']>1:
        a.update(reason='Reset in clip')
        return a
    ff=clip['frames'][25:]
    legs=np.array([s['legs'] for s in ff])
    x=legs[:,:,[1,3],0].mean(axis=2)
    h=legs[:,:,[1,3],1].min(axis=2)-.06
    contacts=np.array([s['contact'] for s in ff])
    a.update(speed=(ff[-1]['distance']-ff[0]['distance'])/6.96,
             mean_abs_tilt_deg=np.mean(np.abs([s['tilt'] for s in ff])),
             right_ahead=np.mean(x[:,0]>x[:,1]))
    events=[]
    for i,side in enumerate(('r','l')):
        supports=runs(contacts[:,i])
        lengths=[]
        lifts=[]
        delta=x[:,i]-x[:,1-i]
        for (_,off),(start,_) in zip(supports,supports[1:]):
            lift=np.max(h[off:start,i])
            h0,h1=h[start-1,i],h[start,i]
            t=np.clip(h0/(h0-h1),0.,1.) if h0!=h1 else 1.
            placement=delta[start-1]+t*(delta[start]-delta[start-1])
            lifts.append(lift)
            lengths.append(placement)
            if placement>=.10 and lift>=.01:
                events.append((start,i))
        if len(lengths)<3:
            a.update(reason='Insufficient strikes')
            return a
        a.update({f'placement_{side}_m': np.median(lengths),f'clearance_{side}_m':np.median(lifts),
                  f'forward_share_{side}':np.mean(np.array(lengths)>=.10),
                  f'clear_share_{side}':np.mean(np.array(lifts)>=.01)})
    alternating=[]
    for event in sorted(events):
        if not alternating or alternating[-1][1]!=event[1]:
            alternating.append(event)
    interval=np.diff([t for t,k in alternating])
    r,l=a['placement_r_m'],a['placement_l_m']
    a.update(verified_proxy_n=len(alternating),span_s=interval.sum()*.04,
             cv=interval.std()/interval.mean() if len(interval)>0 else None,
             asym=2*abs(r-l)/(r+l) if min(r,l)>0 else None)
    if not (1.0<=a['speed']<=1.60 and a['mean_abs_tilt_deg']<=10 and .25<=a['right_ahead']<=.75 and min(r,l)>=.15):
        a.update(reason='Missed progress, posture, lead or placement screen')
    elif min(a['forward_share_r'],a['forward_share_l'],a['clear_share_r'],a['clear_share_l'])<.75:
        a.update(reason='Too few lifted or forward strikes')
    else:
        a.update(reason='Candidate for new sensor run')
    return a


def main():
    data=[]
    for d in (src/'p3b101',src/'p3b302'):
        for chk in json.loads((d/'checkpoints.json').read_bytes()):
            if chk['steps'] not in (2000000,10000000):
                data.append(sample(d,chk))
    pool=[r for r in data if r['reason']=='Candidate for new sensor run']
    for i,r in enumerate(sorted(pool,key=lambda t:(not (t['span_s']>=5. and t['cv']<=.30),
                                                  t['asym'], -min(t['clearance_l_m'],t['clearance_r_m']))),1):
        r['rank_25fps']=i
        print(i,r['policy'],r['steps'],r['asym'],r['cv'],r['span_s'])
    data.sort(key=lambda r:r.get('rank_25fps',1e6))
    keys=list(dict.fromkeys(k for r in data for k in r))
    with (out/'Calibration-Previews.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,keys)
        w.writeheader()
        w.writerows(data)

if __name__=='__main__':
    main()
