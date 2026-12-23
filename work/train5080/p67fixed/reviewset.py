"""Produce blind contact and motion records from each eight-second archive clip."""
import io,hashlib,json,zipfile,secrets
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from grab import OUT,HERE
def geometry(p):
    t=p[:,2]
    h=np.column_stack((np.zeros(len(t)),p[:,1]-.2*np.cos(t)))
    def shift(a,dist):
        return np.column_stack((-dist*np.sin(a),-dist*np.cos(a)))
    pts=[h,h-shift(t,.4)]
    for offset in (3,6):
        a=t-p[:,offset]
        b=a-p[:,offset+1]
        c=b-p[:,offset+2]
        k=h+shift(a,.45)
        heel=k+shift(b,.50)
        toe=heel+.20*np.column_stack((np.cos(c),-np.sin(c)))
        pts.extend((k,heel,toe))
    return np.stack(pts,1)
def build():
    anon=OUT/'Review';anon.mkdir(exist_ok=True)
    private=HERE/'private'/'assignment.json'
    assert not private.exists()
    r=secrets.SystemRandom()
    cases=[('Rapid','R0','R3'),('Toe','T0','T1'),('Flight','F0','F1')];r.shuffle(cases)
    mapping={}
    with zipfile.ZipFile(HERE/'private'/'baseline.zip') as z:
        summary=json.loads(z.read('baseline/summary.json'))
        for i,(track,*arms) in enumerate(cases):
            r.shuffle(arms)
            letter='ABC'[i]
            table=[];data={}
            matched=summary[track]['matched_starts']
            seq=list(range(51_010_000+['Rapid','Toe','Flight'].index(track)*10_000,51_010_020+['Rapid','Toe','Flight'].index(track)*10_000))
            r.shuffle(seq)
            mapping[letter]=dict(track=track,arms=arms,seq=seq,matched=[j+1 for j,k in enumerate(seq) if k in matched])
            for side,arm in enumerate(arms):
                name='baseline/'+arm+'/'
                raw=z.read(name+'trajectories.npz')
                assert hashlib.sha256(raw).hexdigest()==json.loads(z.read(name+'trajectories.json'))['sha256']
                with np.load(io.BytesIO(raw),allow_pickle=False) as mem:
                    for j,start in enumerate(seq):
                        k=str(start);key=str(j+1)+'xy'[side]
                        data['p'+key]=mem['p'+k];data['f'+key]=mem['f'+k][:,:4]
            np.savez_compressed(anon/(letter+'.npz'),**data)
            for batch in range(4):
                im=Image.new('RGB',(1500,1080),'white');d=ImageDraw.Draw(im)
                for row in range(10):
                    j=5*batch+row//2+1
                    key=str(j)+'xy'[row%2]
                    p=data['p'+key];f=data['f'+key];g=geometry(p)
                    y=108*row
                    if row%2==1:d.rectangle((0,y,1499,y+107),fill='#f1f5fa')
                    d.text((6,y+35),letter+key,fill='#0d223a')
                    d.line((40,y+70,1499,y+70),fill='#9eb3c7')
                    for frame in range(36):
                        t=int(frame*1000/36)
                        if t>=len(g):continue
                        xy=[(int(61+40*frame+x*38),int(y+68-h*38)) for x,h in g[t]]
                        d.line([xy[0],xy[1]],fill='#19293d',width=3)
                        for off,col in [(2,'#c55813'),(5,'#1975c6')]:
                            d.line([xy[0],*xy[off:off+3]],fill=col,width=2)
                    for foot,col in [(0,'#c55813'),(1,'#1975c6')]:
                        y0=y+73+13*foot
                        d.text((13,y0),'RL'[foot],fill=col)
                        for x in range(0,len(f)-3,4):
                            if max(f[x:x+4,foot])>=.05:
                                d.rectangle((41+int(x*.36),y0,42+int(x*.36),y0+9),fill=col)
                im.save(anon/(letter+str(batch+1)+'.png'))
    private.write_text(json.dumps(mapping))
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(anon.iterdir())}
    (anon/'hashes.json').write_text(json.dumps(manifest,indent=2))
    print('Created',len(manifest),'anonymized review files')
if __name__=='__main__':build()
