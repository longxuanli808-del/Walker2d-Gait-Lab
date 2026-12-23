"""Create a local, blinded Walker2d motion packet from raw diagnostic bundles."""
from pathlib import Path
import argparse, csv, hashlib, json, secrets, shutil, tempfile
import numpy as np

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contact_trace(z):
    """Physical contact for display, kept at the raw 500 Hz sample rate."""
    bits = np.zeros(len(z), dtype='u1')
    for k in (0,1):
        changes=np.diff(np.r_[0,(z[:,k]>=.05).astype('i1'),0])
        for i,j in zip(np.flatnonzero(changes==1),np.flatnonzero(changes==-1)):
            if j-i>=4:
                bits[i:j] |= 1<<k
    return ''.join(map(str,bits.tolist()))


def coordinates(q):
    """World-space endpoints from the stock Walker2d-v5 chain in metres."""
    q=q.astype('f8')
    x,z,t=q[:,:3].T
    hx,hz=x-.2*np.sin(t),z-.2*np.cos(t)
    joints=[2*x-hx,2*z-hz,hx,hz]
    centres=[]
    for i in (3,6):  # right, left
        a=t-q[:,i]
        b=a-q[:,i+1]
        c=b-q[:,i+2]
        kx,kz=hx-.45*np.sin(a),hz-.45*np.cos(a)
        ax,az=kx-.50*np.sin(b),kz-.50*np.cos(b)
        tx,tz=ax+.20*np.cos(c),az-.20*np.sin(c)
        joints.extend((kx,kz,ax,az,tx,tz))
        centres.append((ax+tx)/2.)
    return np.stack(joints,axis=1), centres[0]-centres[1]


def records(path):
    header=json.loads(path.with_suffix('.json').read_bytes())
    if header['sha256'] != sha(path) or header['label'] != path.stem:
        raise ValueError('Source identity check failed for '+path.name)
    starts=[r['start'] for r in header['episodes']]
    if not starts or starts!=header['starts'] or len(set(starts))!=len(starts):
        raise ValueError('Inconsistent source starts')
    with np.load(path,allow_pickle=False) as data:
        for prefix in ('p','f'):
            actual=[k for k in data.files if k.startswith(prefix)]
            if len(actual)!=len(starts) or set(actual)!={prefix+str(i) for i in starts}:
                raise ValueError('Unmatched source starts for '+path.name)
        for record in header['episodes']:
            name=str(record['start'])
            q,z=data['p'+name],data['f'+name]
            n=record['steps']
            if (n<=0 or n>1000 or q.shape!=(n+1,9) or z.shape!=(n*4,5)
                or not np.isfinite(q).all() or not np.isfinite(z).all() or np.any(z<0)):
                raise ValueError('Invalid pose or contact data')
            pose,gap=coordinates(q)
            # Only display coordinates, contact states and foot order enter the HTML.
            lead=np.select([gap[:-1]>=.1,gap[:-1]<=-.1],[1,2],default=0)
            shown=dict(p=np.rint(pose*1000).astype('i4').tolist(),
                       c=contact_trace(z),l=''.join(map(str,lead.tolist())))
            key=dict(source=path.stem,start=name,training_steps=header['steps'],
                     train_seed=header['train_seed'],group=header['group'],
                     source_sha256=header['sha256'],initial_hash=record['initial_hash'])
            yield shown,key


def montage(packet,trial,f):
    from PIL import Image,ImageDraw,ImageFont
    W,H=1590,850
    img=Image.new('RGB',(W,H),'#f5f7fa')
    d=ImageDraw.Draw(img)
    R,L,ink,muted='#e76726','#1971b9','#152e41','#496276'
    def draw(x,y,s,size=20,col=ink):
        try: font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size)
        except OSError:
            try: font=ImageFont.truetype('DejaVuSans.ttf',size)
            except OSError:
                try: font=ImageFont.load_default(size=size)
                except TypeError: font=ImageFont.load_default()
        d.text((x,y),s,fill=col,font=font)
    draw(32,22,'Walker2d   /   Blind review   /   '+packet+'   /   '+trial['id'],29)
    draw(1100,25,'Left leg',23,L)
    draw(1220,25,'Right leg',23,R)
    draw(1350,25,'Loaded foot',23,'#108461')
    n=len(trial['p'])-1
    start=125 if n>=250 else 0
    # First 1.32 s after warm-up at 120 ms spacing catches a local gait cycle.
    times=np.rint(np.linspace(start,min(start+165,n),12)).astype(int)
    coords=np.asarray(trial['p']).reshape(-1,8,2)*.001
    s=min(118,112/max(.01,np.max(np.abs(coords[:,:,0]-coords[:,1:2,0]))),203/max(1.,coords[:,:,1].max()))
    for j,t in enumerate(times):
        u,v=32+(j%6)*256,78+(j//6)*294
        d.rounded_rectangle((u,v,u+244,v+278),12,fill='white')
        draw(u+12,v+9,f'{t/125:.3f} s',19,muted)
        xy=coords[t]
        pts=[(round(u+122+s*(x-xy[1,0])),round(v+246-s*h)) for x,h in xy]
        d.line((u+9,v+246,u+233,v+246),fill='#a0b4c2',width=2)
        z=int(trial['c'][t*4]) if t<n else 0
        for k,leg,col in [(1,(1,5,6,7),L),(0,(1,2,3,4),R)]:
            seg=[pts[i] for i in leg]
            d.line(seg,fill=col,width=8,joint='curve')
            for px,py in seg[1:]:d.ellipse((px-4,py-4,px+4,py+4),fill=col)
            rad=round(.06*s)
            d.line(seg[2:],fill=col,width=2*rad)
            for px,py in seg[2:]:d.ellipse((px-rad,py-rad,px+rad,py+rad),fill=col)
            if z&(1<<k):
                x=(seg[2][0]+seg[3][0])//2
                d.line((x-10,v+250,x+10,v+250),fill='#108461',width=4)
        d.line((pts[0],pts[1]),fill=ink,width=10)
    draw(32,676,'Full recorded interval',19,muted)
    draw(1390,676,f'0 to {n/125:.3f} s',19,muted)
    for j,(title,bits,mask,col) in enumerate([('Left load',trial['c'],2,L),('Right load',trial['c'],1,R),('Lead 10+ cm',trial['l'],0,ink)]):
        y=711+38*j
        draw(32,y-4,title,18,muted)
        d.rectangle((194,y,1556,y+18),fill='#dce6ec')
        for i,b in enumerate(bits):
            if (int(b)&mask) or (not mask and b!='0'):
                color=col if mask else (L if b=='2' else R)
                d.rectangle((194+i*1362//len(bits),y,194+(i+1)*1362//len(bits),y+18),fill=color)
    img.save(f)


def build(paths,folder,count):
    rows=[rec for path in paths for rec in records(path)]
    if not rows or len({(r['source_sha256'],r['start']) for _,r in rows})!=len(rows):
        raise ValueError('Empty packet or duplicate diagnostic trial')
    secrets.SystemRandom().shuffle(rows)
    packet=secrets.token_hex(5)
    shown=[];keys=[]
    for i,(row,key) in enumerate(rows,1):
        label=f'T{i:03d}'
        shown.append(dict(id=label,**row))
        keys.append(dict(packet=packet,trial=label,**key))
    (folder/'private').mkdir()
    keypath=folder/'private'/'answer-key.csv'
    with keypath.open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(keys[0]))
        w.writeheader()
        w.writerows(keys)
    html=(HERE/'page.html').read_text(encoding='utf8')
    payload=json.dumps(dict(packet=packet,trials=shown),allow_nan=False,separators=(',',':'))
    assert html.count('__PACKET__')==1 and '<' not in payload
    (folder/'review.html').write_text(html.replace('__PACKET__',payload),encoding='utf8')
    if count:
        (folder/'stills').mkdir()
        for row in shown[:count]:
            montage(packet,row,folder/'stills'/(row['id']+'.png'))
    return packet,len(rows)


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--out',required=True,type=Path,help='A new packet folder')
    arg.add_argument('--montages',type=int,default=0,help='Number of anonymous still sheets (requires Pillow)')
    arg.add_argument('bundles',nargs='+',type=Path)
    args=arg.parse_args()
    out=args.out.absolute()
    if out.exists() or args.montages<0:
        arg.error('Use a new output folder and a nonnegative montage count')
    out.parent.mkdir(exist_ok=True,parents=True)
    tmp=Path(tempfile.mkdtemp(dir=out.parent))
    try:
        packet,n=build(args.bundles,tmp,args.montages)
        tmp.rename(out)
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise
    print(f'Packet {packet}   {n} trials   {out/"review.html"}')
    print('Keep private/answer-key.csv separate until ratings have been locked.')

if __name__=='__main__':
    main()
