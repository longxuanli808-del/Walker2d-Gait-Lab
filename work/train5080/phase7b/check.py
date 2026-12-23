from pathlib import Path
from html.parser import HTMLParser
from csv import DictReader
import json
import subprocess
p=Path(__file__).resolve().parents[3]/'outputs/Train5080/Phase7-Continuous'
class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.dots={}
        self.script=''
        self.options=[]
        self.changes={}
        self.linkfiles=[]
        self.arms=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ['meta','link']:return
        self.stack.append((tag,a.get('class','')))
        if tag=='article':
            self.code=a['data-pair']
            self.dots[self.code]=[]
            self.changes[self.code]=[]
        if tag=='option':self.options.append(a['value'])
        if a.get('class')=='metric':self.dots[self.code].append(0)
        if a.get('class')=='dot':self.dots[self.code][-1]+=1
        if tag=='a' and a['href'][0]!='#':
            self.linkfiles.append(a['href'])
            assert (p/a['href']).is_file()
        if tag=='tr' and self.stack[-2][0]=='tbody':self.arms+=1
    def handle_endtag(self,tag):
        assert self.stack.pop()[0]==tag
    def handle_data(self,s):
        if not self.stack:return
        if self.stack[-1][0]=='script':self.script+=s
        if self.stack[-2:]==[('div','delta'),('b','')]:self.changes[self.code].append(float(s.split()[0].replace('−','-')))
h=Check()
h.feed((p/'Report.html').read_text(encoding='utf-8'))
assert not h.stack
assert h.options==list(h.dots.keys()) and len(h.dots)==6 and h.arms==12 and len(h.linkfiles)==4
def read(file):
    with (p/file).open() as f:return list(DictReader(f))
data=read('Paired-changes.csv')
trials=read('Trials.csv')
assert len(data)==126 and len(trials)==240
for k,vals in h.dots.items():
    comp=[r for r in data if r['contrast']==k[0]+'-'+k[1] and r['order']=='both']
    assert len(comp)==7 and vals==[int(x['paired_valid']) for x in comp]
    for i,r in enumerate(comp):
        assert abs(h.changes[k][i]-float(r['mean_change']))<=.00501
        sub=[{x['start']:float(x[r['metric']]) for x in trials if x['case']==r['case'] and x['arm']==a and x['gait']=='True'} for a in k]
        ids=sub[0].keys() & sub[1].keys()
        assert len(ids)==vals[i]
        assert abs(sum(sub[0][j]-sub[1][j] for j in ids)/len(ids)-float(r['mean_change']))<2e-8
    print(k,vals)
harness="""
const codes=JSON.parse(process.argv[1]), ps=codes.map(pair=>({dataset:{pair}}));
const control={value:codes[0],addEventListener(k,f){this[k]=f}};
const document={getElementById(id){if(id==='choice')return control},querySelectorAll(q){if(q==='article')return ps}};
const window={addEventListener(){}};
"""+h.script+"""
for(const p of ps) {
 control.value=p.dataset.pair;
 control.change();
 if(ps.filter(x=>!x.hidden).length!==1||p.hidden)throw Error(control.value)
}
console.log("Six selections and 42 paired summaries match. All four datasets linked.");
"""
subprocess.run(['node','-e',harness,json.dumps(h.options)],check=True)
