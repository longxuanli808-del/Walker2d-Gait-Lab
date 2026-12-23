from pathlib import Path
import subprocess as sp,json,csv,re,shutil,sys,os
import figures
STAGE=Path(__file__).resolve().parent
W=STAGE/'author'
O=STAGE.parent/'tmp/pdfs/phase9'
O.mkdir(exist_ok=True,parents=True)
D=W/'data'
title=json.loads((STAGE.parents[1]/'outputs/Train5080/Paper/submission.draft.json').read_text())['title']
abstract=(W/'abstract.txt').read_text().strip()
R=json.loads((W/'results.json').read_text())
cases={'Rapid':'Rapid steps','Toe':'Toe support','Flight':'Flight'}
def table(items):
    row=lambda r:'| '+' | '.join(map(str,r))+' |'
    return '\n'.join([row(items[0]),row(['---']+['---:']*(len(items[0])-1))]+[row(r) for r in items[1:]])
E=[['Case','Arm','Walk','Falls','Other','Joint','MAE','Response','Order']]
for c,n in cases.items():
    for a in 'UCHF':
        r=R['arms'][c+'-'+a]
        E.append([n,a,r['valid'],r['falls'],r['other_invalid'],r['joint'],*['%.3f'%r['valid_means'][k] for k in ['speed_mae_m_s','speed_gap_m_s']],'/'.join(str(r['order_joint'][o]) for o in ['slow-first','fast-first'])])
labels=['Step rate (Hz)','Foot separation (cm)','Loaded heel height (cm)','Above 5 cm (%)','Missed lowering (%)','Unsupported time (%)','Longest interval (ms)']
M=[['Case','Measure','n','C','F','Delta']]
for r in csv.DictReader((D/'Paired-changes.csv').open()):
    if r['contrast']=='F-C' and r['order']=='both':
        M.append([cases[r['case']],labels[len(M)-1],r['paired_valid'],'%.3f'%float(r['reference_mean']),'%.3f'%float(r['comparison_mean']),('%+.3f'%float(r['mean_change']) if float(r['mean_change']) else '0.000')+(' pp' if r['unit']=='%' else '')])
S=(STAGE/'paper.src').read_text().replace('@@ENDPOINTS@@',table(E)).replace('@@CONTINUOUS@@',table(M))
def fig(tag,desc):
    return r'\begin{center}\includegraphics[width=\linewidth]{'+tag+r'.pdf}\end{center}'+'\n'+r'{\small\noindent '+desc+r'\par}'
F={'JOINT':fig('Joint',r'Figure 1. \textbf{Joint successes out of 20 attempts.} A walker must pass the gait screen, avoid the original fault and respond to the command. The two history formats give identical results in all three cases.'),
   'SCHEDULE':fig('Schedule',r'Figure 2. \textbf{Commanded speed in m/s over eight seconds.} The shaded first second is excluded from scoring. Both orders begin and end at 1.30 m/s.'),
   'PAIRED':fig('Pairs',r'Figure 3. \textbf{Each square is one matched start.} Columns follow ascending start identifiers within each case. Plus and minus mark gains and losses for F relative to C. A cross marks two failed attempts.')}
raw=re.sub(r'@@[A-Z]+@@\s*','',S).strip()+'\n'
(W/'draft.md').write_text(raw)
(W/'manuscript.md').write_text('# '+title+'\n\n## Abstract\n\n'+abstract+'\n\n'+raw)
figures.build(W,O)
def tabtex(p):
    items=[[s.strip() for s in ln.strip('|').split('|')] for ln in p.splitlines()]
    head,rows=items[0],items[2:]
    align={'Arm':'lcrrrrrrr','Training seed':'lrlrr','C':'lccccr','Both':'lrrrrr','Measure':'llrrrr'}[head[1]]
    entries=[]
    for j,row in enumerate([head]+rows):
        if j and head[1] in ('Arm','Measure') and j>1:
            if row[0]==rows[j-2][0]: row=['']+row[1:]
            else:entries.append(r'\midrule')
        esc=[v.replace('%',r'\%') for v in row]
        if j==0:esc=[r'\textbf{'+v+'}' for v in esc]
        entries.append(' & '.join(esc)+r' \\')
        if j==0: entries.append(r'\midrule')
    return '\n'.join([r'\begin{center}\small\renewcommand{\arraystretch}{1.12}\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}'+align+r'@{}}\toprule',*entries,r'\bottomrule\end{tabular*}\end{center}'])
def latex(t):
    def replace_table(match):
        tag='TAB'+str(len(tabs))
        tabs[tag]=tabtex(match.group(0))
        return '@@'+tag+'@@'
    tabs=dict(F)
    t=re.sub(r'^\|[^\n]*(?:\n\|[^\n]*)+',replace_table,t,flags=re.M)
    t=re.sub(r'@@([A-Z0-9]+)@@',r'PDFMARK\1MARKEND',t)
    out=sp.run(['pandoc','-f','markdown+tex_math_dollars-smart','-t','latex','--wrap=none','--top-level-division=section'],text=True,input=t,capture_output=True,check=True).stdout
    for k,v in tabs.items():out=out.replace('PDFMARK'+k+'MARKEND',v)
    out=re.sub(r'\\section\{(References|Appendix [AB].*?)\}',lambda m:r'\section*{'+m[1]+'}',out)
    return out
T=r"""\documentclass{article}
\usepackage[preprint,nonatbib]{neurips_2025}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{microtype,graphicx,amsmath,booktabs,enumitem,xcolor}
\usepackage[hidelinks]{hyperref}
\definecolor{linkcolor}{HTML}{1F526E}
\hypersetup{colorlinks=true,urlcolor=linkcolor,pdftitle={"""+title+r"""},pdfauthor={Anonymous},pdfsubject={Walker2d fixed-seed case studies, local draft}}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\setlist[itemize]{leftmargin=1.45em,topsep=3pt,itemsep=3pt,parsep=0pt}
\makeatletter
\renewcommand{\@noticestring}{Working paper \quad $\cdot$ \quad Local draft for review \quad $\cdot$ \quad 18 December 2026}
\makeatother
\title{"""+title.replace('? ','?'+r'\\'+'\n').replace(' in LLM-',r'\\'+'\nin LLM-')+r"""}
\author{Anonymous Authors}
\begin{document}
\maketitle
\begin{abstract}
"""+abstract+r"""
\end{abstract}
"""
T+='\n\\clearpage\n'.join(latex(x) for x in S.split('@@PAGE@@'))+r'\end{document}'+'\n'
(O/'Paper.tex').write_text(T)
for _ in range(2):
    p=sp.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','Paper.tex'],cwd=O,stdout=sp.PIPE,stderr=sp.STDOUT)
    log=p.stdout.decode(errors='replace')
    (O/'build.log').write_text(log)
    if p.returncode:print(log[-750:]);sys.exit(1)
print('\n'.join(l for l in log.splitlines() if 'Overfull' in l or 'Output written' in l))
import pypdfium2 as pdf
from PIL import Image
f=pdf.PdfDocument(O/'Paper.pdf')
sheet=Image.new('RGB',(4*320,((len(f)+3)//4)*412),'#bbbdc2')
for i,page in enumerate(f):
    im=page.render(scale=1.4).to_pil().convert('RGB')
    im.save(O/f'view{i+1}.png')
    im.thumbnail((314,406))
    sheet.paste(im,((i%4)*320+3,(i//4)*412+3))
    print(i+1, ' '.join(page.get_textpage().get_text_bounded().split())[:55])
sheet.save(O/'sheet.png')
