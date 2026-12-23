from lookfeet import *
import csv
from html import escape
out=d.parent.parent
trials=json.loads(Path('footlead.json').read_bytes())
assert len(trials)==80
with (out/'Pilot-Foot-Positions.csv').open('w',newline='') as fh:
    writer=csv.DictWriter(fh,fieldnames=trials[0].keys())
    writer.writeheader()
    writer.writerows(trials)
p=json.loads(gzip.decompress((d/'3-2000000.gz').read_bytes()))
def diagram(i):
    fs=p['clips'][i]['frames'][25:]
    diffs=[(mid(f,0)-mid(f,1))*100 for f in fs]
    assert len(diffs)==175 and len({f['episode'] for f in fs})==1
    label=['R0 · Baseline','R1 · Proposed repair'][i]
    x=lambda j:65+840*j/175
    y=lambda v:157-2*v
    grid=''.join(f'<path d="M65 {y(v)}H905" stroke="{("#8997a7" if v==0 else "#d9e1eb")}"/><text x="54" y="{y(v)+5}" text-anchor="end">{v}</text>' for v in (60,40,20,0,-20))
    grid+=''.join(f'<text x="{x(j*25)}" y="223" text-anchor="middle">{j+1}s</text>' for j in range(8))
    lines=' '.join(f'{x(j):.2f},{y(v):.2f}' for j,v in enumerate(diffs))
    return f"""<section><div><b>{label}</b><strong>Right foot ahead in {sum(v>0 for v in diffs)} / 175 frames</strong></div>
    <svg viewBox="0 0 940 234" aria-label="{label} signed distance in centimeters"><rect x="65" y="17" width="840" height="140" fill="#fff6eb"/><rect x="65" y="157" width="840" height="46" fill="#eef6ff"/>{grid}<polyline fill="none" stroke="#13294b" stroke-linejoin="round" stroke-width="2.5" points="{lines}"/></svg></section>"""
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Which foot moves ahead? | Phase 4B</title>
<style>body{max-width:960px;margin:2rem auto;background:#f4f7fb;color:#13294b;font:16px/1.5 system-ui;padding:0 1rem}header{color:#a43e07;letter-spacing:.08em;font-size:13px;font-weight:700}h1{letter-spacing:-.04em;margin:6px 0;font-size:32px}p{margin:8px 0 15px}section{background:white;border:1px solid #dce4ed;border-radius:13px;padding:14px 12px;margin:10px 0}div{display:flex;flex-wrap:wrap;justify-content:space-between;padding:0 .7rem}strong{color:#a43e07}svg{display:block;width:100%;font:14px system-ui;fill:#50657e}small{display:block;color:#435b76}a{color:#165399}</style>
<header>PHASE 4B &nbsp; / &nbsp; PAIR 3 &nbsp; / &nbsp; 2,000,000 STEPS &nbsp; / &nbsp; EXPLORATORY</header>
<h1>Which foot moves ahead?</h1>
<p>R1 switched support 28 times in 7 seconds. The right foot stayed ahead in every recorded frame. Switching weight between feet can still leave one foot trailing.</p>
<p><b>Foot position difference (cm)</b> &nbsp; Above zero, the right foot leads. Below zero, the left foot leads.</p>"""+diagram(0)+diagram(1)+"""
<small>Walker2d-v5 · Training seed 8101 · Preview seed 191000 · 25 frames/s · First second excluded. Each point uses the horizontal position of the right foot center minus the left, measured halfway from ankle to toe. Support changes use the 500 Hz load trace. Neither trace measures continuous sliding.</small>
<p><b>Separate check of the impact pilot.</b> In Pair 2, R1 passed the original screen on all 20 evaluation starts. The right foot led in 99.1% of the sampled positions. The left foot supplied 55.0% of the vertical impulse.</p>
<small>Post hoc check of the two pilots · 875 positions per episode at 125 Hz from 1.000 to 7.992 seconds. Right lead and ankle lead are proportions. The original screens are unchanged. <a href="Pilot-Foot-Positions.csv">Download pilot positions summary (80 episodes)</a></small></html>"""
(out/'Foot-Lead.html').write_text(page)
print(out, len(page))

