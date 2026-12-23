from pathlib import Path
import json,statistics,gzip,sys
from statistics import mean,median
d=Path('../../../outputs/Train5080/Phase4B/Viewer/cache')
def mid(f,i):
    g=f['legs'][i]
    return (g[1][0]+g[-1][0])/2
def heights(f,i):
    g=f['legs'][i]
    return min(g[1][1],g[-1][1])
def diag(fs):
    n=len(fs)
    if fs[-1]['episode']>1: return 'incomplete'
    out=[]
    for i in (0,1):
        side="RL"[i]
        dx=[mid(f,i)-f['hip'][0] for f in fs]
        z=[heights(f,i) for f in fs]
        lead=[mid(f,i)-mid(f,1-i) for f in fs]
        land=[lead[j] for j,f in enumerate(fs) if j>0 and f['contact'][i] and not fs[j-1]['contact'][i]]
        def s(l):return str(round(100*median(l))) if l else '--'
        out+=['%s c=%3d dx=%3d:%3d z=%2d:%2d lead=%3d hit=%3s/%2d'%(side,sum(f['contact'][i] for f in fs),round(min(dx)*100),round(max(dx)*100),round(min(z)*100),round(max(z)*100),round(max(lead)*100),s(land),len(land))]
    return ' '.join(out)
def show(i,N=6):
    for f in sorted(d.glob(str(i)+'-*.gz'),key=lambda x:int(x.stem.split('-')[1]))[-N:]:
        packet=json.loads(gzip.decompress(f.read_bytes()))
        for a,c in enumerate(packet['clips']):
            m=packet['metrics'][a]
            print('%d %7d R%d hz %4.1f min %4.1f '%(i,c['steps'],a,m['switch_hz'] or 0,(m['minor'] or 0)*100),diag(c['frames'][25:]))
if __name__=='__main__':
    for j in (1,2,3,4,5,6):show(j,12 if j==3 else 1)
