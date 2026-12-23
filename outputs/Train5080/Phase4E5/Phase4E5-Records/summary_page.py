"""Static, offline trial lookup with no network dependencies."""
from pathlib import Path
from html import escape
import csv,json,sys
base=Path(__file__).resolve().parent
out=Path(sys.argv[1]) if len(sys.argv)>1 else base.parents[2]/'outputs/Train5080/Phase4E5'
def read(n):
    return list(csv.DictReader((out/n).open(encoding='utf8')))
def number(x,units='',digits=2):
    return (f'{float(x):.{digits}f}'+units) if x!='' else '—'
trials=read('Start-analysis.csv')
pairs=read('Phase4E5-Pairs.csv')
assert len(trials)==40*len(pairs)
names={'target':'Walk with rapid short steps','walk':'Walk without target','miss':'Full duration, failed walking','early':'Ended early'}
markers=dict(target='T',walk='W',miss='M',early='×')
html='''<!doctype html><html lang="en"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Walker2d | Baseline comparison</title>
<style>
*{box-sizing:border-box}html{background:#f2f5f9;font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#13294b}
body{margin:0 auto;max-width:1160px;padding:30px 20px}header,section{padding:26px 30px;background:white;border-radius:15px;margin-bottom:17px;border:1px solid #dbe3ed}
header{background:#13294b;color:white;border-top:5px solid #ff5f05}h1,h2,p{margin:0 0 10px}h1{font-size:clamp(24px,4vw,37px);letter-spacing:-.025em}h2{font-size:20px}
header p{max-width:860px;color:#e4edfa}small{font-size:13px}header small{color:#ffba8c;font-weight:700;letter-spacing:.12em}
.legend{display:flex;flex-wrap:wrap;gap:8px 18px;margin:10px 0 16px;font-size:13px}.legend span{display:flex;align-items:center;gap:6px} .legend b{padding:2px 7px;border-radius:5px}
.grid{display:grid;grid-template-columns:repeat(20,minmax(24px,1fr));gap:5px}.wide{min-width:635px}.scroll{overflow:auto;padding:4px;margin:0 -4px}
.grid button{border:none;border-radius:6px;padding:9px 0;font:700 15px -apple-system,sans-serif;cursor:pointer}
button:hover,button:focus,.grid button[aria-pressed=true]{outline:2px solid #13294b;outline-offset:1px}
.target{background:#ffd0b2;color:#8e3500}.walk{background:#b7ecdf;color:#075e51}.miss{background:#dbd6f3;color:#453489}.early{background:#e1e7ef;color:#384963}
.row{display:flex;align-items:center;gap:20px;margin:14px 0 5px}.row small{font-variant-numeric:tabular-nums}
.detail{background:#f2f6fc;padding:14px 17px;margin-top:22px;border-radius:9px;min-height:99px}
.detail p{margin:5px 0 0}.note,footer{color:#435771}a{color:#155fa2}footer{padding:4px 10px}footer a{margin-right:18px}
@media(max-width:670px){section,header{padding:18px}body{padding:15px 9px}}
</style>
<header><small>WALKER2D &nbsp; / &nbsp; PHASE 4E.5 &nbsp; / &nbsp; CPU PPO</small>
<h1>Does the baseline reproduce rapid short steps?</h1>
<p>A and B use identical R0 rewards, starting weights and evaluation resets within each seed. Only B stops the optimizer early when the estimated KL divergence exceeds 0.0225. Each fit collects 2 million steps.</p></header>
<section><h2>Paired evaluations</h2><p class="note">Each column within a seed uses the same initial state. Select a tile to see both outcomes. Every row contains 20 trials from one fitted policy.</p><div class="legend">'''
for k,n in names.items():html+=f'<span><b class="{k}">{markers[k]}</b>{n}</span>'
html+='</div></section>'
for p in pairs:
    seed=p['seed']
    html+=f'<section id="s{seed}"><h2>Training seed {seed}</h2><div class="scroll"><div class="wide">'
    detail=[]
    for arm in ['off','on']:
        data=[t for t in trials if t['seed']==seed and t['arm']==arm]
        starts=[r['start'] for r in data]
        if arm=='off':ids=starts
        assert ids==starts and len(ids)==20 and len(set(ids))==20
        walks=int(p['walks_'+arm]);hits=int(p['events_'+arm])
        assert hits==sum(r['result']=='target' for r in data)
        assert walks==sum(r['result'] in ('target','walk') for r in data)
        tag='A' if arm=='off' else 'B'
        events=f'{hits}/{walks}' if walks else 'unassessable'
        html+=f'<div class="row"><b>{tag} · KL stop {arm}</b><small>Walking {walks}/20 &nbsp; · &nbsp; Target among walks {events}</small></div><div class="grid">'
        for i,r in enumerate(data):
            s=r['result']
            hint=escape(f"{tag} · Start {r['start']} · {names[s]}")
            html+=f'<button class="{s}" title="{hint}" aria-label="{hint}" data-col="{i}">{markers[s]}</button>'
            if arm=='off':detail.append([r['start']])
            text=names[s]+' · '+number(r['seconds'],' s',3)
            if s in ('walk','target'):text+=' · '+number(r['cadence_hz'],' steps/s')+' · '+number(r['lead_cm'],' cm lead')
            if s=='miss':text+=' · Failed checks '+r['failed_checks']
            if s=='early':text+=' · End height '+number(r['end_z_m'],' m',3)
            text+=' · Max separation in first 0.8 s '+number(r['max_first_800ms_cm'],' cm')
            detail[i].append(tag+' · '+text)
        html+='</div>'
    html+='</div></div><div aria-live="polite" class="detail"></div><script type="application/json">'+json.dumps(detail).replace('<','\\u003c')+'</script></section>'
html+='''<section><h2>Reading the results</h2>
<p>A pass requires at least 16 of 20 walks and rapid short steps in at least 30% of the walks on each training seed. A trial counts as a target only if it passes all walking checks and exceeds 5 steps/s with median forward foot placement below 30 cm. Lead is the distance between foot centers at touchdown. The separation measure in the first 0.8 seconds is descriptive only.</p>
<p class="note">These are baseline reliability checks on two previously tested training seeds. There is no repair condition here. A policy that fails to walk has no interpretable target rate.</p></section>
<footer><a href="Phase4E5-Report.md">Report</a><a href="Phase4E5-Episodes.csv">Trial scores</a><a href="Phase4E5-Compute.csv">Optimizer logs</a><a href="Protocol.json">Design</a></footer>
<script>
for(const section of document.querySelectorAll('section[id]')){
 const values=JSON.parse(section.querySelector('script').textContent), box=section.querySelector('.detail'), tiles=section.querySelectorAll('button');
 function show(i){
  box.replaceChildren();
  values[i].forEach((t,j)=>{const b=document.createElement(j?'p':'strong');b.textContent=j?t:'Start '+t;box.append(b)});
  tiles.forEach(t=>t.setAttribute('aria-pressed',String(+t.dataset.col===i)))
 }
 for(const btn of tiles)btn.addEventListener('click',()=>show(+btn.dataset.col));
 show(0)
}
</script></html>'''
(out/'Trial-view.html').write_text(html,encoding='utf8')
