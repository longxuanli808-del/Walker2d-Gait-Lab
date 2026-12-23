"""Describe complete trials separately from the registered matched estimates."""
from pathlib import Path
import json, csv, statistics, sys, numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'src'))
import detector
dest=here.parents[2]/'outputs'/'Train5080'/'Phase4E5'
raw=here/'archive/results/p4e05/diagnostics'
def build():
    data=list(csv.DictReader((dest/'Phase4E5-Episodes.csv').open()))
    pairs=list(csv.DictReader((dest/'Phase4E5-Pairs.csv').open()))
    doc=['# Rapid short steps | Support check','',
        'Post hoc diagnostic. Both feet are treated as unsupported if neither bears at least 5% of body weight for the required contact duration (8 ms). The preset limit is 10% unsupported time. Alternative load cutoffs describe sensitivity only. No acceptance decision is changed. The zero column uses raw force samples without the duration filter. A lack of measured normal load is not a direct measurement of foot height.','',
        'Means include all complete trials within an arm, including walking failures. Incomplete trials still count against walking. The last seven seconds of each complete trial were scored at 500 Hz. A trial with no walking pass has no target label.','',
        '| Seed | Arm | Full | Walks | Target / walks | Zero load | 3% cutoff | 5% cutoff | 10% cutoff | Over limit at 5% |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    out=[]
    for pair in pairs:
        for i,arm in enumerate(('off','on')):
            seed=pair['seed']
            label='s'+seed+'-cadence'+str(i)+'-'+str(int(pair['training_steps'])//1000000)+'M'
            group=[r for r in data if r['seed']==seed and r['arm']==arm]
            assert len(group)==20
            full=[r for r in group if r['full']=='True']
            good=[r for r in full if r['gait']=='True']
            hit=sum(r['fast_short']=='True' for r in good)
            arr=[]
            with np.load(raw/(label+'.npz'),allow_pickle=False) as bundle:
                for r in group:
                    rec=dict(seed=seed,arm=arm,start=r['start'],full=r['full'],gait=r['gait'])
                    if r['full']=='True':
                        z=bundle['f'+r['start']][500:].astype('f8')
                        assert z.shape==(3500,5)
                        rec['zero']=float(np.mean((z[:,:2]==0.).all(axis=1)))
                        for gate,key in ((3,'flight_3'),(5,'unloaded'),(10,'flight_10')):
                            val=detector.scan(z,gate/100.)['unloaded']
                            assert abs(val-float(r[key]))<1e-8
                            rec['at_'+str(gate)]=val
                        rec['over_limit']=rec['at_5']>.10
                        assert rec['over_limit']==(r['ground']=='False')
                        arr.append(rec)
                    out.append(rec)
            means=[f"{100*statistics.mean(x[k] for x in arr):.2f}%" if arr else '—' for k in ('zero','at_3','at_5','at_10')]
            events=f'{hit}/{len(good)}' if good else '—'
            bad=f"{sum(row['over_limit'] for row in arr)}/{len(arr)}" if arr else '—'
            doc.append('| '+' | '.join([seed,arm,f'{len(full)}/20',f'{len(good)}/20',events,*means,bad])+' |')
            print(doc[-1])
    doc+=['','[Contact data by start](Support.csv) · [Paired results](../Phase4E5-Report.md) · [Locked study](../Protocol.json)']
    outdir=dest/'MotionAudit'
    with (outdir/'Support.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in out for k in row)))
        w.writeheader()
        w.writerows(out)
    (outdir/'Support.md').write_text('\n'.join(doc)+'\n',encoding='utf8')
if __name__=='__main__':build()
