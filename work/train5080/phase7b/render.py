"""Render the offline companion to the fixed Phase 7 decisions in analyze.py."""
labels={'U':'Unchanged reward','C':'Current information','H':'Chronological history','F':'Structured history'}
gains={'Rapid':'1.25','Toe':'2','Flight':'1'}
def fmt(v,dp,sign=False):
    f=('{:+.' if sign and v!=0 else '{:.')+str(dp)+'f}'
    return f.format(v).replace('-','−')

def figure(t,code):
    a,b=code
    pairs=[(x,y) for x,y in zip(R[t][a],R[t][b]) if x['gait'] and y['gait']]
    n=len(pairs)
    out=[f'<section class="case"><h3>{NAMES[t]} <small>{n} of 20 matched starts</small></h3>']
    for field,key,m,label,unit,dp,extent in M[t]:
        d=next(x for x in contrasts if x['contrast']==a+'-'+b and x['metric']==key and x['order']=='both')
        assert n==d['paired_valid']
        def pos(value):
            return f'{50+50*value/extent:.4f}%'
        du=d['delta_unit']
        delta=fmt(d['mean_change'],dp,True)
        mini=f'{d["lower"]} lower · {d["same"]} equal · {d["higher"]} higher'
        out.append(f'<div class="metric"><div><strong>{label}</strong><div class="levels">{b} {fmt(d["reference_mean"],dp)} → {a} {fmt(d["comparison_mean"],dp)} {unit}</div></div>')
        out.append(f'<div class="plot" aria-hidden="true"><div class="track"><i class="zero"></i>')
        for i,(x,y) in enumerate(pairs):
            this=(x[field]-y[field])*m
            out.append(f'<i class="dot" style="left:{pos(this)};top:{5+90*i/(n-1):.1f}%"></i>')
        out.append(f'<i class="avg" style="left:{pos(d["mean_change"])}"></i></div><div class="axis"><span>−{extent:g}</span><span>0</span><span>+{extent:g} {du}</span></div></div>')
        out.append(f'<div class="delta"><b>{delta} {du}</b><small>{mini}</small></div></div>')
    out.append('</section>')
    return ''.join(out)
def panel(code):
    a,b=code
    return (f'<article data-pair="{code}"'+('' if code=='FC' else ' hidden')+f'><p class="desc"><b>{a} − {b}</b> &nbsp; {labels[a]} minus {labels[b].lower()}</p>'+
            ''.join(figure(t,code) for t in SOURCES)+'</article>')
def table(t):
    seed,steps=SOURCES[t]
    out=[f'<section class="case"><h3>{NAMES[t]} <small>Seed {seed} · {steps//1000000}M steps per arm · {gains[t]}× cue gain</small></h3>',
         f'<div class="scroll"><table aria-label="{NAMES[t]} outcomes"><thead><tr><th>Arm</th><th>Walk /20</th><th>Falls</th><th>Other failures</th><th>Faults / walks</th><th>Joint /20</th><th>Repair</th><th>Overall</th></tr></thead><tbody>']
    for r in summary:
        if r['case']!=t:continue
        a=r['arm']
        cells=[r['valid'],r['falls'],r['other_invalid'],f'{r["target_events"]}/{r["valid"]}',r['joint'],r['decision'].capitalize(),'Pass' if r['passed'] else 'Hold']
        out.append(f'<tr><th scope="row">{a} · {labels[a]}</th>'+''.join(f'<td>{v}</td>' for v in cells)+'</tr>')
    out.append('</tbody></table></div></section>')
    return ''.join(out)
html=(HERE/'report.html').read_text(encoding='utf-8')
slots={'OPTIONS':''.join(f'<option value="{code}">{code[0]} − {code[1]}</option>' for code in PAIRS),
       'PANELS':''.join(panel(p) for p in PAIRS),'TABLES':''.join(table(t) for t in SOURCES)}
for k,v in slots.items():html=html.replace('@@'+k+'@@',v)
assert '@@' not in html
(OUT/'Report.html').write_text(html,encoding='utf-8')
