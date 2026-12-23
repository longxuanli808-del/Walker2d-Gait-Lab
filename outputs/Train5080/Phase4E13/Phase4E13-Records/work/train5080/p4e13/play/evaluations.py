"""Static evaluation rows beneath the preview, built only from locked offline scores."""
import json
from html import escape

def build(folder):
    scores=json.loads((folder/'queue.json').read_bytes())['scores']
    rows=[]
    for hold in (True,False):
        for arm,m in [(0,2)]+[(1,k) for k in ((2,10) if hold else (2,4,6,8,10))]:
            tag=f's37401-flight{arm}-{m}M'+('-hold' if hold else '')
            s=scores[tag]
            assert s['total']==20
            n=s['walking']
            assert 0<=s['strict_walks']<=n<=s['full']<=20
            assert s['strict_walks']+s['symptom_n']==n
            if n:
                count=f"{s['symptom_n']}/{n}"
                avg=f"{s['unloaded']:.2%}"
            else:
                count='Unscored'
                avg='—'
            v=s['strict_walks']
            ident=f"score{arm}{m}{int(hold)}"
            title="Held-out" if hold else "Development"
            cells=[title,f'R{arm} · {m}M',f"{s['full']}/20",f"{n}/20",f"{v}/20",count,avg]
            html=''.join('<td>'+escape(c)+'</td>' for c in cells)
            rows.append(f'<tr id="{ident}">{html}</tr>')
    return """<section class="evaluation" aria-label="Walking evaluation">
    <h2>Walking evaluation</h2>
    <p>Each row covers 20 starts. The replay above uses a separate preview start.</p>
    <div class="scroll"><table>
    <thead><tr><th>Starts</th><th>Policy</th><th>Full 8 s</th><th>Walks</th><th>Strict walks</th><th>Excess flight</th><th>Mean flight time (%)</th></tr></thead>
    <tbody>"""+''.join(rows)+"""</tbody></table></div>
    <p>Walks must pass the gait checks, including alternating foot placement and left–right symmetry. The flight screen allows up to 20% unsupported time. Strict walks allow up to 10%. Excess flight and mean flight time use only passing walks. A dash means no walk qualified.</p>
    </section>"""
