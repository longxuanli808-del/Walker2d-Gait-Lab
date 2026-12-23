"""Read-only reconstruction of horizontal foot-center paths from archived joint angles."""
from pathlib import Path
import verify,zipfile,math,hashlib,json,statistics
from statistics import mean,median
from math import sin,cos
root=Path(__file__).resolve().parent
dst=root.parents[2]/'outputs/Train5080/Phase4'
old=root.parent/'p4/archive/results/p4walk01/diagnostics'
prior=root/'archive/results/p4b01/diagnostics'
def center(q,t):
    a=q[2]-q[t]
    b=a-q[t+1]
    c=b-q[t+2]
    ankle=-.45*sin(a)-.50*sin(b)
    return ankle+.10*cos(c),ankle
def take(f):
    d=json.loads(f.with_suffix('.json').read_bytes())
    assert hashlib.sha256(f.read_bytes()).hexdigest()==d['sha256']
    e=json.loads(f.with_suffix('.scores.json').read_bytes())['episodes']
    with zipfile.ZipFile(f) as z:
        for row in e:
            start=row['start']
            assert row['full']
            xs=verify.floats(z,'p'+str(start),(1001,9))
            out=[]
            for j in range(125,1000):
                q=xs[9*j:9*j+9]
                r,ar=center(q,3)
                l,al=center(q,6)
                out.append((100*(r-l),100*(ar-al)))
            yield row,out
def check():
    refs={(e['group'],e['start']):e for e in json.loads((root/'footlead.json').read_bytes())}
    for f in prior.glob('s71*.npz'):
        for e,pts in take(f):
            x=refs.pop((f.stem.split('-')[1],e['start']))
            dx,da=zip(*pts)
            for k,v in dict(right_lead=mean(d>0 for d in dx),left_over5cm=mean(d < -5 for d in dx),min_lead_cm=min(dx),max_lead_cm=max(dx),mean_lead_cm=mean(dx),ankle_right_ahead=mean(d>0 for d in da)).items():
                assert abs(x[k]-v)<1e-7,(k,x[k],v)
    assert not refs
def switches(xs,eps):
    last=0
    count=0
    for d in xs:
        if abs(d)<=eps:continue
        sign=1 if d>0 else -1
        if sign==-last:count+=1
        last=sign
    return count
def records():
    for arm in (0,1):
        f=old/f's6103-load{arm}-10M.npz'
        for e,pts in take(f):
            dx,da=zip(*pts)
            row=dict(arm='R'+str(arm),start=e['start'],right_ahead_pct=100*mean(d>0 for d in dx),left_ahead_pct=100*mean(d<0 for d in dx),right_ankle_ahead_pct=100*mean(d>0 for d in da),min_R_minus_L_cm=min(dx),max_R_minus_L_cm=max(dx),mean_R_minus_L_cm=mean(dx),lead_changes=switches(dx,0),lead_changes_5cm=switches(dx,5),lead_changes_10cm=switches(dx,10),support_switches_per_s=e['switch_hz'],left_impulse_pct=100*e['left_load'],right_impulse_pct=100*e['right_load'],sustained_slip_pct=100*e['slip_fraction'],speed=e['post_speed'])
            yield row,dx
if __name__=='__main__':
    check()
    a=list(records())
    for i in [0,1]:
        rows=[e for e,x in a if e['arm']==f'R{i}']
        print(i,len(rows))
        for k in list(rows[0])[2:]:
            vals=[r[k] for r in rows]
            print(k,round(min(vals),4),round(mean(vals),4),round(max(vals),4))

