"""Build one publication figure from the verified per-episode CSV. No model inference."""
import csv
import os
from pathlib import Path
import sys
import tempfile
import statistics
import math

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parents[2]/'outputs/Train5080/Phase4E10'
cache=tempfile.TemporaryDirectory()
os.environ['MPLCONFIGDIR']=cache.name
os.environ['XDG_CACHE_HOME']=cache.name
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, patches
from matplotlib.ticker import MultipleLocator

navy, muted, line = '#122b49','#435b75','#dce4ed'
blue,orange,teal,red,empty='#1c5ea7','#c94809','#087866','#a1284b','#d9e1eb'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':navy,
                     'axes.labelcolor':muted,'xtick.color':muted,'ytick.color':muted,
                     'axes.edgecolor':line,'pdf.fonttype':42,'axes.axisbelow':True})
with (OUT/'Phase4E10-Episodes.csv').open(encoding='utf-8',newline='') as file:
    rows=list(csv.DictReader(file))
assert len(rows)==320
def truth(x):
    assert x in ('True','False')
    return x=='True'
def group(split,arm,n):
    a=sorted([r for r in rows if r['split']==split and r['arm']==arm and int(r['added_steps'])==n*1000000],key=lambda r:int(r['start']))
    first=510000 if split=='held' else 481000
    assert [int(r['start']) for r in a]==list(range(first,first+20))
    w=[r for r in a if truth(r['gait'])]
    return a,w
def category(r):
    return 'Excluded' if not truth(r['gait']) else {(True,True):'Both',(True,False):'Toe only',(False,True):'Rapid only',(False,False):'Neither'}[truth(r['symptom']),truth(r['fast_short'])]
def txt(x,y,s,size=10,color=navy,bold=False,**kwargs):
    return fig.text(x,y,s,fontsize=size,color=color,weight='bold' if bold else 'normal',va='center',**kwargs)
def box(x,y,w,h,c):
    fig.add_artist(patches.Rectangle((x,y),w,h,facecolor=c,linewidth=0,transform=fig.transFigure))
fig=plt.figure(figsize=(13.6,8.7),dpi=130)
txt(.05,.953,'WALKER2D     /     PHASE 4E.10                                        CPU PPO     ·     TRAINING SEED 47401',10,blue,True)
txt(.05,.90,'Heel lowering after eight million more training steps',21,navy,True)
txt(.05,.854,'Each policy resumed from its own +2M checkpoint. Step counts start at the shared C policy, which had already trained for 8M steps.',11,muted)
box(.05,.812,.90,.0016,line)
txt(.05,.777,'Development trials',13,navy,True)
txt(.475,.777,'●  U   Unchanged reward',10.5,blue,True)
txt(.705,.777,'◆  H   Loaded heel reward',10.5,orange,True)
xs=[2,4,6,8,10]
for idx,(x0,heading) in enumerate([(.084,'Passed walking checks  /  20 starts'),(.558,'Heel clearance during loading  (cm)')]):
    ax=fig.add_axes([x0,.510,.384,.188])
    ax.set_title(heading,loc='left',color=navy,fontsize=11,fontweight='bold',pad=11)
    high=20
    for arm,color,marker,ls in [('U',blue,'o','-'),('H',orange,'D','--')]:
        walks=[group('development',arm,n)[1] for n in xs]
        values=[len(w) if not idx else statistics.mean(float(r['heel_cm']) for r in w) if w else float('nan') for w in walks]
        high=max(high,*[y for y in values if math.isfinite(y)])
        ax.plot(xs,values,color=color,marker=marker,linestyle=ls,lw=2.2,ms=7 if arm=='U' else 5.6,markeredgecolor='white',markeredgewidth=.8)
    ax.set_xlim(1.6,10.4)
    ax.set_xticks(xs,[f'+{x}M' for x in xs])
    ax.spines[['top','left','right']].set_visible(False)
    ax.set_ylim(0,math.ceil(high/5)*5+.8)
    ax.yaxis.set_major_locator(MultipleLocator(5))
    ax.tick_params(length=0,pad=5,labelsize=9.5)
    ax.grid(axis='y',color=line)
    if idx==0:
        ax.axhline(16,color='#60758c',ls=':',lw=1.35,zorder=0)
        ax.text(.01,.08,'Dotted line = 16-walk minimum',color=muted,fontsize=8.6,transform=ax.transAxes,backgroundcolor='white')
txt(.05,.452,'Heel clearance averages the median height in each passing walk. The toe-support test below instead counts individual stances.',10,muted)
box(.05,.422,.90,.0016,line)
txt(.05,.388,'Held-out trials',13,navy,True)
palette={'Toe only':orange,'Rapid only':blue,'Both':red,'Neither':teal,'Excluded':empty}
for x0,(label,color) in zip((.397,.505,.630,.714,.813),palette.items()):
    box(x0,.381,.009,.014,color)
    txt(x0+.014,.388,label,9.3,muted,True)
left=.210
delta=.0243
for i in range(20):
    txt(left+(i+.5)*delta,.345,str(i+1),8,muted,ha='center')
txt(.05,.345,'Model',9,muted,True)
for col,lab in zip([.75,.837,.925],['Walks','Toe','Rapid']):
    txt(col,.345,lab,9,muted,True,ha='center')
for i,(arm,n,lab) in enumerate([('Source',0,'C    Source'),('U',2,'U    +2M'),('H',2,'H    +2M'),('U',10,'U    +10M'),('H',10,'H    +10M')]):
    y=.309-.042*i
    armcolor={'Source':navy,'U':blue,'H':orange}[arm]
    txt(.05,y,lab,10.2,armcolor,True)
    all_trials,passed=group('held',arm,n)
    for j,r in enumerate(all_trials):
        box(left+j*delta+.0015,y-.0155,delta-.003,.031,palette[category(r)])
    count=len(passed)
    vals=[f'{count}/20']+[str(sum(truth(r[field]) for r in passed))+'/'+str(count) if count else '—' for field in ('symptom','fast_short')]
    for x0,val in zip((.75,.837,.925),vals):
        txt(x0,y,val,10,navy,True,ha='center')
txt(.05,.088,'Columns align the same 20 starts across models. Toe and rapid-step rates use passing walks only. Excluded trials failed the walking screen.',9.5,muted)
txt(.05,.055,'Toe support means at least 80% of stances on either foot lacked sustained heel lowering to within 2 cm under load. See the report for speed-matched tests.',9.3,muted)
for ext in ('png','pdf'):
    fig.savefig(OUT/('Phase4E10-Figure.'+ext),dpi=160,facecolor='white')
plt.close(fig)
cache.cleanup()
