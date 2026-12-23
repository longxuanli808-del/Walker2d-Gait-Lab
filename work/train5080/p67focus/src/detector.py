"""Fixed exploratory screen. Operates only on recorded arrays. No policy labels are used."""
from pathlib import Path
import numpy as np,json
P=json.loads(Path(__file__).with_name('rules.json').read_bytes())['specification']
hz=500
def ticks(key):return round(P[key]*hz)
def runs(x):
    q=np.diff(np.r_[0,np.asarray(x,dtype='i1'),0])
    return list(zip(np.flatnonzero(q==1),np.flatnonzero(q==-1)))
def clean(x,minimum):
    y=np.zeros(len(x),dtype=bool)
    for i,j in runs(x):
        if j-i>=minimum:y[i:j]=True
    return y
def consecutive(x):return int(max((j-i for i,j in runs(x)),default=0))
def scan(z,gate=.05):
    z=z.astype('f8');n=len(z);load=z[:,:2]
    assert z.ndim==2 and z.shape[1]==5 and n>=1000 and np.isfinite(z).all() and np.min(z)>=0
    stance=np.array([clean(x>=gate,ticks('contact_min_s')) for x in load.T]).T
    # Raw impulse retains short impacts. Durations and switch counts use debounced stance.
    w=load.sum(0);total=w.sum()
    minor=float(np.min(w)/total) if total>0 else None
    dominant=int(np.argmax(w))
    ways=[]
    slip=np.zeros(n,dtype=bool)
    for k in [0,1]:
        for i,j in runs(stance[:,k]&~stance[:,1-k]):
            if j-i>=ticks('exclusive_min_s'):ways.append((i,k))
        for i,j in runs(stance[:,k]):
            start=i+ticks('slip_exclude_initial_s')
            if start<j:slip[start:j]|=clean(z[start:j,2+k]>P['slip_speed_m_s'],ticks('slip_min_s'))
    hops=sum(a[1]!=b[1] for a,b in zip(sorted(ways),sorted(ways)[1:]))
    width=ticks('window_s')
    parts=[]
    for i in range(0,n-width+1,ticks('stride_s')):
        window=load[i:i+width].sum(0)
        parts.append(float(window[1-dominant]/window.sum()) if window.sum()/width>=P['minimum_mean_normal_bw'] else 1.)
    def test(global_max,local_max):
        return bool(minor is not None and minor<=global_max+1e-9 and consecutive(np.array(parts)<=local_max+1e-9)>=P['windows'])
    return dict(right_load=float(w[0]/total) if total else None,left_load=float(w[1]/total) if total else None,
        minor=minor,mean_bw=float(total/n),other_bw=float(z[:,4].mean()),unloaded=float((~stance.any(1)).mean()),
        both=float(stance.all(1).mean()),single=float((stance[:,0]!=stance[:,1]).mean()),
        switches=int(hops),switch_hz=hops*hz/n,slip_fraction=float(slip.mean()),
        slip_max_s=consecutive(slip)/hz,slip_weighted_m_s=float((load*z[:,2:4]).sum()/total) if total else None,
        peak_unloaded_s=consecutive(~stance.any(1))/hz,
        dominant='R' if dominant==0 else 'L',n_windows=int(len(parts)),consecutive_windows=consecutive(np.array(parts)<=P['window_minority_max']+1e-9),
        directional=test(P['overall_minority_max'],P['window_minority_max']),loose=test(.20,.15),strict=test(.10,.05))
def evaluate(x,q,z,gate):
    assert len(q)==x['steps']+1 and len(z)==4*x['steps']
    skip=ticks('warmup_s')
    if not x['full']:return dict(eligible=False,reason='early termination',gait=False,unilateral=None)
    assert x['steps']==1000
    p=q[skip//4:].astype('f8')
    a=scan(z[skip:],gate)
    a['post_speed']=float((p[-1,0]-p[0,0])/7)
    a['tilt_deg']=float(np.abs(np.rad2deg(p[1:,2])).mean())
    a['forward20']=float((np.rad2deg(p[1:,2])>20).mean())
    a['height_min']=float(p[:,1].min())
    a['post_distance']=float(p[-1,0]-p[0,0])
    why='eligible'
    if a['post_speed']<P['minimum_progress_m_s']:why='low progress'
    elif a['mean_bw']<P['minimum_mean_normal_bw']:why='insufficient foot load'
    ok=why=='eligible'
    tests=dict(pace=P['min_speed']<=a['post_speed']<=P['max_speed'],upright=a['tilt_deg']<=P['max_mean_abs_tilt_deg'],
        ground=a['unloaded']<=P['max_flight_share'],balanced=(a['minor'] or 0)>=P['min_foot_share'],
        alternating=a['switch_hz']>=P['min_switches_s'],low_slip=a['slip_fraction']<=P['max_sustained_slip_share'])
    a.update(eligible=ok,reason=why,gait=bool(ok and all(tests.values())),unilateral=a['directional'] if ok else None,**tests)
    return a
def score(rec,file):
    out=[]
    with np.load(file,allow_pickle=False) as z:
        for x in rec['episodes']:
            key=str(x['start'])
            q=z['p'+key];force=z['f'+key]
            a=evaluate(x,q,force,P['threshold_bw'])
            for pct in (3,10):
                s=evaluate(x,q,force,pct/100)
                a['gait_'+str(pct)]=s['gait']
                a['flight_'+str(pct)]=s.get('unloaded')
            out.append(dict(**x,**a))
    return out
def selftest():
    z=np.zeros((3500,5));z[:,0]=1
    assert scan(z)['directional'] and scan(z)['switches']==0
    assert scan(z[:,[1,0,3,2,4]])['directional']
    z[:,:2]=.5
    assert not scan(z)['directional'] and scan(z)['both']==1
    z[:]=0
    assert scan(z)['unloaded']==1 and not scan(z)['directional']
    z[1:4,0]=.07
    assert scan(z)['unloaded']==1
    z[:]=0
    for j in range(14):z[j*250:j*250+125,j%2]=2
    r=scan(z)
    assert r['switches']==13 and r['unloaded']==.5 and not r['directional'] and r['slip_fraction']==0
    z[:]=0;z[:,0]=1;z[100:139,2]=.3
    assert scan(z)['slip_fraction']==0
    z[139,2]=.3
    assert scan(z)['slip_max_s']==.08
    z[:]=0;z[:,0]=.87;z[:,1]=.13
    assert not scan(z)['directional'] and scan(z)['loose']
    z[:]=0;z[:,0]=1;z[:,2]=.3
    assert scan(z)['slip_max_s']==6.98
    assert not evaluate(dict(full=False,steps=10),np.zeros((11,3)),np.zeros((40,5)),.05)['gait']
    print('Detector fixtures passed.',flush=True)

