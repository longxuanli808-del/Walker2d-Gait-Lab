"""Regenerate the equal-budget figure from the phase 4E.14 tables."""
import csv,os,tempfile
from pathlib import Path
from statistics import mean
from math import isclose

cache=tempfile.TemporaryDirectory()
os.environ['MPLCONFIGDIR']=cache.name
os.environ['XDG_CACHE_HOME']=cache.name
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,patches
from matplotlib.lines import Line2D

DEST=Path(__file__).resolve().parents[3]/'outputs/Train5080/Phase4E14'
navy='#142D4F'; muted='#4E627B'; pale='#DCE5EF'; green='#157D77'; orange='#CB4C0A'; blue='#255DA9'
def read(out,name):
    with (out/('Phase4E14-'+name+'.csv')).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def render(out=DEST):
    summaries=read(out,'Summary')
    trials=read(out,'Trials')
    pairs=read(out,'Pairs')
    assert (len(summaries),len(trials),len(pairs))==(14,280,7)
    table={(r['split'],r['arm'],int(r['total_steps'])//1000000):r for r in summaries}
    held='Held-out'
    dev='Development'
    primary=next(t for t in pairs if t['split']==held and int(t['total_steps_per_arm'])==10000000)
    n=int(primary['matched'])
    def ratio(s,den):return str(s)+'/'+str(den) if int(den) else '—'
    def freq(x):return f'{100*float(x):.2f}%' if x else '—'
    def summary(split,arm,m):
        r=table[split,arm,m]
        assert int(r['starts'])==20
        w=int(r['walking']);a=int(r['strict_walks']);b=int(r['excess_flight'] or 0)
        assert a+b==w and int(r['unassessable'])==20-w
        return a,b,20-w
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':navy,'axes.labelcolor':muted,'xtick.color':muted,'ytick.color':muted,'pdf.fonttype':42})
    fig=plt.figure(figsize=(12,8.4),facecolor='white')
    def text(x,y,s,sz=11,color=navy,bold=False,align='left'):
        return fig.text(x,y,str(s),ha=align,va='center',fontsize=sz,color=color,weight='bold' if bold else 'normal')
    def box(x,y,w,h,c):
        fig.add_artist(patches.Rectangle((x,y),w,h,transform=fig.transFigure,color=c,linewidth=0,zorder=-1))
    text(.055,.957,'WALKER2D     /     PHASE 4E.14                                      SEED 37401     /     CPU PPO',10,blue,True)
    text(.055,.904,'Excess flight at equal training budgets',22,navy,True)
    text(.055,.854,'R0 keeps the original reward. R1 adds a penalty when neither foot provides adequate support.',11,muted)
    box(.055,.821,.89,.0015,pale)
    text(.055,.782,'Development trials',13,navy,True)
    colors=[green,orange,pale]
    for x,c,label in zip([.371,.558,.757],colors,['Strict walk','Excess flight','Failed gait check']):
        box(x,.776,.011,.014,c);text(x+.018,.782,label,10,muted)
    ax=fig.add_axes([.092,.463,.835,.275])
    ax.set_ylim(-.1,20.1);ax.set_xlim(-.65,4.65)
    ax.set_xticks(range(5),[f'{v}M' for v in (2,4,6,8,10)],weight='bold',color=navy)
    ax.set_yticks([0,5,10,15,20]);ax.set_ylabel('Trials',labelpad=8)
    ax.tick_params(length=0,pad=5);ax.set_axisbelow(True)
    ax.grid(axis='y',color='#EAF0F5')
    for spine in ax.spines.values():spine.set_visible(False)
    for j,m in enumerate((2,4,6,8,10)):
        for i,arm in enumerate(('R0','R1')):
            x=j+(-.174 if i==0 else .174)
            values=summary(dev,arm,m)
            b=0
            for k,h in enumerate(values):
                if h:
                    ax.bar(x,h,width=.311,bottom=b,color=colors[k],edgecolor='none')
                    if h>=2:
                        ax.text(x,b+h/2,str(h),ha='center',va='center',fontsize=9,weight='bold',color=navy if k==2 else 'white')
                    else:
                        ax.text(x+(-.19 if i==0 else .19),b+.5,'1',color=muted,fontsize=8.3,ha='center',va='center')
                b+=h
            ax.text(x,20.85,arm,ha='center',color=muted,weight='bold',fontsize=9,clip_on=False)
    text(.5,.398,'Total environment steps per policy',10,muted,False,'center')
    box(.055,.37,.89,.0015,pale)
    text(.055,.332,'Held-out trials at 10 million steps',13,navy,True)
    text(.945,.332,'20 starts per policy',10,muted,False,'right')
    box(.055,.261,.89,.043,'#F1F5FA')
    cols=[.071,.244,.372,.514,.648,.776,.928]
    def row(y,values,h=False):
        for i,(x,s) in enumerate(zip(cols,values)):
            text(x,y,s,9.5 if h else 11,muted if h else navy,h or i==0,'left' if i==0 else 'right')
    row(.282,['Policy','Walks','Strict walks','Excess flight','Mean flight','Toe posture','Rapid steps'],True)
    for arm,y in [('R0',.233),('R1',.184)]:
        t=table[held,arm,10];a,b,_=summary(held,arm,10)
        w=t['walking']
        row(y,[arm,ratio(w,20),ratio(a,20),ratio(t['excess_flight'],w),freq(t['mean_unsupported_fraction']),ratio(t['persistent_toe'],t['toe_scored']),ratio(t['rapid_short'],w)])
        box(.055,y-.024,.89,.0015,pale)
    if n:
        comparison=f"Excess flight at matched speeds     R0   {primary['r0_events']}/{n}      R1   {primary['r1_events']}/{n}       ·       {n} matched starts"
    else:comparison='No matched starts. The paired effect cannot be assessed.'
    text(.055,.125,comparison,11,blue,True)
    text(.055,.079,'A qualifying walk passes the gait checks with at most 20% unsupported time. Above 10% counts as excess flight.',9.5,muted)
    text(.055,.05,'Events and means use eligible walks. Matching requires the same start and speeds within 0.20 m/s. Single training seed.',9.5,muted)
    for ext in ('png','pdf'):
        fig.savefig(out/('Phase4E14-Figure.'+ext),format=ext,dpi=180,metadata={'Title':'Excess flight at equal training budgets'})
    plt.close(fig)
if __name__=='__main__':render()
