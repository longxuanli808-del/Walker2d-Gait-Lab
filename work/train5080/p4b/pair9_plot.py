from pair9 import *
import csv
check()
a=list(records())
rr=a[:20]; fix=a[20:]
assert len(rr)==len(fix)==20
assert all(r['start']==t['start'] and r['lead_changes_5cm']==25 and t['lead_changes']==0 and min(z)>0 for (r,x),(t,z) in zip(rr,fix))
with (dst/'Pair9-Foot-Lead.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=a[0][0]);w.writeheader()
    for row,x in a:w.writerow(row)
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pair 9 · When support switches but the leading foot stays the same</title>
<style>
*{box-sizing:border-box}body{max-width:990px;margin:24px auto;background:#f3f6fa;color:#13294b;font:16px/1.46 system-ui,sans-serif;padding:0 16px}
header{font-size:12px;letter-spacing:.09em;color:#375778;font-weight:700}h1{font-size:clamp(23px,3vw,33px);letter-spacing:-.035em;line-height:1.16;margin:10px 0}p{margin:8px 0 16px}
section{background:white;border:1px solid #d9e0e9;border-radius:14px;padding:14px 19px;margin:13px 0}div{display:flex;align-items:center;flex-wrap:wrap;justify-content:space-between;gap:7px}strong{color:#b43f04}select{border:1px solid #afc0d3;background:white;color:#13294b;border-radius:6px;font:inherit;padding:3px}
svg{width:100%;display:block;font:14px system-ui;fill:#344863}small,footer{color:#48617c;font-size:13px}table{width:100%;font-size:14px;border-collapse:collapse}td,th{text-align:right;padding:6px 0;border-bottom:1px solid #e0e6ef}td:first-child,th:first-child{text-align:left}a{color:#10549f}</style>
<header>WALKER2D &nbsp; / &nbsp; PHASE 4 &nbsp; / &nbsp; PAIR 9 &nbsp; / &nbsp; SEED 6103 &nbsp; / &nbsp; 10M STEPS PER POLICY</header>
<h1>Both feet took weight. Only the right foot led in R1.</h1>
<p>Across all 20 starts, the baseline changed which foot was ahead. After the reward edit, the right foot stayed at least 28 cm ahead in every recorded sample after the first second.</p>
<section><div><b>Right foot minus left foot · cm</b><label>Evaluation start &nbsp;<select id="sel" onchange="show(this.selectedIndex)">"""
for r,x in rr:html+=f'<option>{r["start"]}</option>'
html+='''</select></label></div>
<small>Above zero, the right foot leads. Below zero, the left foot leads. Each view compares the same initial state.</small>
<div style="margin:12px 0"><b style="color:#195cb0">R0 · Baseline</b><strong>R1 · Proposed repair</strong></div>
<svg viewBox="0 0 900 320" role="img" aria-label="The blue baseline alternates across zero. The orange repair stays above zero.">
<rect x="52" y="10" width="814" height="183" fill="#fff5ed"/><rect x="52" y="193" width="814" height="88" fill="#eef5fe"/>'''
for v in [60,40,20,0,-20]:
    y=193-v*2.85
    html+=f'<path d="M52 {y}H866" stroke="{("#8793a6" if v==0 else "#d7e0ed")}"/><text x="43" y="{y+5}" text-anchor="end">{v}</text>'
for t in range(8):html+=f'<text x="{52+t*814/7:.2f}" y="306" text-anchor="middle">{t+1} s</text>'
for j,((r,x),(s,y)) in enumerate(zip(rr,fix)):
    html+='<g class="sample" style="display:'+('none' if j else 'inline')+'">'
    for values,color in [(x,'#195cb0'),(y,'#c34403')]:
        points=' '.join(f'{52+i*814/875:.1f},{193-2.85*d:.1f}' for i,d in enumerate(values))
        html+=f'<polyline fill="none" points="{points}" stroke="{color}" stroke-width="2.3" stroke-linejoin="round"/>'
    html+='</g>'
html+='''</svg></section>
<section><b>Across all 20 paired starts</b><table><thead><tr><th>Measure</th><th>R0</th><th>R1</th></tr></thead><tbody>'''
for k,title,fmt in [('right_ahead_pct','Right foot ahead','%.1f%%'),('mean_R_minus_L_cm','Mean signed separation','%+.1f cm'),('support_switches_per_s','Changes of support','%.2f / s'),('left_impulse_pct','Left share of vertical impulse','%.1f%%'),('speed','Forward speed','%.2f m/s')]:
    html+='<tr><td>'+title+'</td>'+''.join('<td>'+(fmt%mean(row[k] for row,x in rows))+'</td>' for rows in (rr,fix))+'</tr>'
html+='''<tr><td>Original walking screen</td><td>20/20</td><td>20/20</td></tr></tbody></table>
<p>Pair 9 tested whether either foot carried less than 30% of vertical impulse. That condition never appeared in the baseline, so this pair could not demonstrate a repair.</p></section>
<footer>Post hoc analysis of archived positions from 1.000 to 7.992 seconds. Positions use foot centers at 125 Hz, with 17,500 samples per policy. Support uses 500 Hz force traces. Continuous sliding cannot be inferred from foot order. The original criteria remain unchanged. <a href="Pair9-Foot-Lead.csv">Episode data (CSV)</a></footer>
<script>function show(i){document.querySelectorAll('.sample').forEach((el,j)=>{el.style.display=i===j?'inline':'none'})}</script></html>'''
assert html.count('<polyline')==40 and '100.0%' in html
(dst/'Pair9-Foot-Lead.html').write_text(html)
print(html[html.index('<tbody>'):html.index('</tbody>')])
