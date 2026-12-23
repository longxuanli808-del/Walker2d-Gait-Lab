from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
import json,csv
def build(workspace, out):
    R=json.loads((workspace/'results.json').read_text())
    rows=list(csv.DictReader(open(workspace/'data/Trials.csv')))
    cases=['Rapid','Toe','Flight']
    names=['Rapid steps','Toe support','Flight']
    colors=['#758497','#2e5e94','#138177','#bf4d17']
    ink='#17293f'
    def start(filename,height):
        nonlocal c
        c=Canvas(str(out/(filename+'.pdf')),pagesize=(396,height),invariant=True)
        c.setTitle(filename)
    def label(x,y,s,size=8.3,how=0,bold=False,col=ink):
        c.setFillColor(HexColor(col))
        c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        [c.drawString,c.drawCentredString,c.drawRightString][how](x,y,str(s))
    def rect(x,y,w,h,col):
        c.setFillColor(HexColor(col)); c.rect(x,y,w,h,fill=1,stroke=0)
    def line(x,y,u,v,col,w=.5):
        c.setStrokeColor(HexColor(col)); c.setLineWidth(w); c.line(x,y,u,v)
    c=None
    start('Joint',99)
    for i,cond in enumerate(['U   Unchanged','C   Current only','H   Chronological','F   Structured']):
        y=66-15*i
        label(1,y,cond,8.6,bold=i==3)
        for j,case in enumerate(cases):
            x=86+105*j
            if i==0:label(x+40,85,names[j],9.2,1,True)
            n=R['arms'][case+'-'+'UCHF'[i]]['joint']
            rect(x,y-1,80,8,'#e9edf2')
            if n:rect(x,y-1,n*4,8,colors[i])
            label(x+95,y,n,8.4,2,True)
            if i==3:
                line(x,14,x+80,14,'#93a3b3')
                for k in [0,10,20]:
                    line(x+k*4,14,x+k*4,12,'#93a3b3')
                    label(x+k*4,3,k,7,1,False,'#435367')
    c.save()
    start('Schedule',88)
    for j,name in enumerate(['Slow first','Fast first']):
        x=30+199*j
        label(x+77,77,name,8.6,1,True)
        rect(x,18,19.5,51,'#edf0f4')
        for k,v in enumerate([1.10,1.30,1.50]):
            label(x-5,21+k*19,'%.2f'%v,7.4,2)
            line(x,24+k*19,x+156,24+k*19,'#d8e0e7')
        for k in range(5):
            xx=x+39*k
            line(xx,18,xx,69,'#d8e0e7')
            label(xx,6,str(2*k)+(' s' if k==4 else ''),7.5,1)
        seq=[1,2*j,2-2*j,1]
        line(x+19.5,18,x+19.5,69,'#98a3ae',.8)
        for k,v in enumerate(seq):
            a=x+k*39; y=24+19*v
            if k:line(a,y,a,24+19*seq[k-1],colors[j+1],1.3)
            line(a,y,a+39,y,colors[j+1],2.35)
    c.save()
    start('Pairs',84)
    styles={(True,True):('#c5d5e5','Both'),(True,False):('#0b796f','F only'),(False,True):('#c64c12','C only'),(False,False):('#49576b','Neither')}
    for j,(col,l) in enumerate(styles.values()):
        rect(78+75*j,71,9,8,col); label(91+75*j,72,l,8.2)
    for j,case in enumerate(cases):
        y=50-j*17
        label(1,y+2,names[j],8.6,bold=True)
        data={(int(t['start']),t['arm']):t['joint']=='True' for t in rows if t['case']==case}
        for i,t in enumerate(sorted({k[0] for k in data})):
            col,l=styles[(data[t,'F'],data[t,'C'])]
            x=78+15.85*i
            rect(x,y,14,12,col)
            label(x+7,y+3.3,{'F only':'+','C only':'-','Neither':'x','Both':''}[l],9,1,True,'#ffffff')
    for i in range(20): label(85+15.85*i,4,i+1,7.0,1)
    c.save()
