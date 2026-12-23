"""Secondary contact sensitivity audit. Never changes scores or launches jobs."""
import sys,csv,json,hashlib,io,zipfile
from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home/'src'))
from measures import _motion
from stride import _kinematics,_stances
base=home.parents[2]/'outputs'/'Train5080'
def datasets():
    path=base/'Phase4E/Calibration/Discovery-7302.zip'
    with zipfile.ZipFile(path) as z:
        key=next(n[:-4] for n in z.namelist() if n.endswith('.npz'))
        yield key,z.read(key+'.npz'),json.loads(z.read(key+'.scores.json'))
    for name,run in [('p4e','p4e01'),('p4e2','p4e02')]:
        folder=home.parent/name/'archive/results'/run/'diagnostics'
        for path in sorted(folder.glob('*.npz')):
            yield path.stem,path.read_bytes(),json.loads(path.with_suffix('.scores.json').read_bytes())['episodes']
def audit(q,z,r):
    q,z=q[125:].astype('f8'),z[500:].astype('f8')
    x,h=_kinematics(q)
    hip=q[:,0]-.2*np.sin(q[:,2])
    m=_motion(x,h,hip,z)
    old=_motion(x,h,q[:,0],z)
    assert r['drag_ok']==old['drag_ok']
    assert m['step_hz']==r['step_hz']
    events=[]
    for k in range(2):
        st=_stances(z[:,k])
        for (_,off),(start,end) in zip(st,st[1:]):
            swing=h[(off+3)//4:(start+3)//4,k]
            if not swing.size or swing.max()<.01 or end-start<10:continue
            pts=[np.interp(start/4,np.arange(len(x)),x[:,j]+hip) for j in range(2)]
            if pts[k]-pts[1-k]<.1:continue
            v=z[start:end,k+2]*(z[start:end,k]>=.05)/500
            events.append((start,k,pts[k],sum(v[:10]),sum(v)))
    alt=[]
    for a in sorted(events):
        if not alt or alt[-1][1]!=a[1]:alt.append(a)
    ans=dict(drag_pass_recomputed=m['drag_ok'],drag_label_changed=m['drag_ok']!=old['drag_ok'],
             max_drag_recomputed_ms=round(1000*max(m['drag_r_s'],m['drag_l_s'])),n_events=len(alt))
    if m['step_hz'] is not None:
        assert len(alt)==m['landings_l']+m['landings_r']
        t,leg,pos,slip20,slip=np.asarray(alt).T
        ans.update(cadence_hz=m['step_hz'],placement_cm=100*m['placement_m'],
           successive_distance_cm=100*np.median(np.diff(pos)),
           initial_loaded_motion_cm=100*np.median(slip20),loaded_motion_cm=100*np.median(slip))
    return ans
def main():
    rows=[]
    out=base/'Phase4E'/'MotionAudit'
    out.mkdir(exist_ok=True)
    body=['# Rapid short steps | Contact cross-check','',
        'Post hoc sensitivity analysis. The registered classifications remain unchanged. The original drag calculation used torso translation for the horizontal hip position. This check uses the hip joint position (torso x minus 0.20 sin of torso pitch). The last seven seconds of complete eight-second trials are considered. The drag column counts changes in that check across all complete trials.','',
        'Distances and frequency below are medians across walking passes only. Placement measures the forward lead of the landing foot over the other foot at that instant. Successive distance measures the distance in world coordinates between alternating landing centers. Motion integrates the absolute, force-weighted tangential contact speed when loaded at or above 5% of body weight, over the first 20 ms or the full stance. This is a slip indicator and cannot establish net sliding distance. Units are cm and steps/s.','',
        '| Checkpoint | Complete | Walks | Drag changes | Frequency | Placement | Successive distance | Motion 20 ms | Motion full |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label,data,episodes in datasets():
        subset=[]
        assert len(episodes)==20
        with np.load(io.BytesIO(data),allow_pickle=False) as tr:
            for r in episodes:
                k=str(r['start'])
                row=dict(label=label,sha256=hashlib.sha256(data).hexdigest(),start=k,full=r['full'],walk=r['gait'])
                if r['full']:row.update(audit(tr['p'+k],tr['f'+k],r))
                rows.append(row)
                subset.append(row)
        ok=[a for a in subset if a['walk']]
        def med(field):
            return ('%.2f'%np.median([a[field] for a in ok])) if ok else '—'
        fields=['cadence_hz','placement_cm','successive_distance_cm','initial_loaded_motion_cm','loaded_motion_cm']
        body.append('| '+' | '.join(map(str,[label,sum(a['full'] for a in subset),len(ok),sum(a.get('drag_label_changed',False) for a in subset),*map(med,fields)]))+' |')
        print(body[-1])
    (out/'Audit.md').write_text('\n'.join(body)+'\n',encoding='utf8')
    with (out/'Audit.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for a in rows for k in a)))
        w.writeheader();w.writerows(rows)
if __name__=='__main__':
    main()
    if (base/'Phase4E2/Protocol.json').is_file():
        import subprocess
        subprocess.run([sys.executable,'-B',str(home/'audit_intervals.py')],check=True)
        subprocess.run([sys.executable,'-B',str(home/'case_summary.py')],check=True)

