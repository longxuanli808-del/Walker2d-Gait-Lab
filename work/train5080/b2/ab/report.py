import csv, json, html
from collect_ab import dest,home,store,run
from metrics import calc
scores,mem,meta=calc()
a,b=[scores[10**7][g] for g in 'AB']
def chart(col,title,scale,top,unit):
    def X(x):return 32+x/10000000*290
    def Y(y):return 142-y*scale/top*124
    svg=f'<figure><h3>{title}</h3><svg viewBox="0 0 346 175" role="img" aria-label="{title} across 10 million training steps">'
    for i in range(3):
        y=142-62*i
        svg+=f'<path d="M32 {y}H322" stroke="#dfe6ed"/><text x="26" y="{y+4}" text-anchor="end">{i*top/2:g}{unit}</text>'
    for i in range(0,11,2):
        svg+=f'<text x="{32+i*29}" y="161" text-anchor="middle">{i}M</text>'
    for k,color in [('A','#1a5da3'),('B','#c64b03')]:
        pts=[(X(n),Y(pair[k][col]),pair[k][col]*scale,n,pair[k]['n']) for n,pair in scores.items()]
        path=' '.join(f'{x},{y}' for x,y,_,_,_ in pts)
        svg+=f'<polyline fill="none" points="{path}" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>'
        for x,y,v,n,m in pts:
            fill=color if m==20 else 'white'
            svg+=f'<circle cx="{x}" cy="{y}" r="3.1" fill="{fill}" stroke="{color}" stroke-width="1.7"><title>{k} at {n:,} steps • {v:.2f}{unit} • {m} episodes</title></circle>'
    return svg+'</svg></figure>'
def row(n,k):
    v=scores[n][k]
    return f"""<tr class="{k}"><td>{n:,}</td><th scope="row">{k}</th><td>{v['speed']:.2f}</td><td>{v['flight']:.1%}</td><td>{v['tilt']:.2f}°</td><td>{v['switches_per_s']:.2f}</td><td>{v['completion']} / {v['n']}</td></tr>"""
plots=chart('speed','Mean forward speed (m/s)',1,6,'')+chart('flight','Time airborne',100,80,'%')+chart('tilt','Mean absolute trunk tilt',1,32,'°')
data=''.join(row(n,k) for n in scores for k in 'AB')
s=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Walking under two reward functions | Walker2d-v5</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f7fb;color:#142b4a;font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}}main{{max-width:1150px;margin:auto;padding:32px 4vw 62px}}nav,.key,.plots{{display:flex;gap:14px;align-items:center;flex-wrap:wrap}}nav{{font-size:12px;font-weight:650;letter-spacing:.05em;border-top:4px solid #13294b;padding:12px 0}}nav strong{{margin-right:auto}}a{{color:#145590;text-underline-offset:3px}}h1{{font-size:clamp(28px,3.3vw,43px);letter-spacing:-.04em;line-height:1.1;margin:26px 0 15px}}h2{{font-size:22px;letter-spacing:-.02em;margin:30px 0 9px}}h3{{font-size:15px;margin:0 0 6px}}p{{margin:6px 0 13px;max-width:95ch}}.lead{{font-size:18px;max-width:83ch}}.key{{font-size:13px;font-weight:650}}.A th,.a{{color:#1a5da3}}.B th,.b{{color:#b63d02}}.plots{{gap:10px;margin:12px 0}}figure,.table{{margin:0;border:1px solid #dfe6ee;border-radius:12px;background:white;overflow:auto}}figure{{flex:1 1 265px;padding:14px 12px 4px}}svg{{display:block;width:100%}}svg text{{font:11px Arial;fill:#4a617c}}.note{{font-size:13px;color:#485e79}}table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}}td,th{{text-align:right;padding:6px 13px}}th:first-child,td:first-child{{text-align:left}}thead{{background:#13294b;color:#fff;font-size:12px}}.B td,.B th{{border-bottom:1px solid #e3e8f1}}tr:nth-last-child(-n+2){{background:#edf4ff;font-weight:700}}details{{margin:22px 0}}summary{{cursor:pointer;font-weight:650}}@media print{{body{{background:white;font-size:12px}}main{{padding:0}}nav a{{display:none}}figure{{flex:1 1 0}}td,th{{font-size:10px;padding:3px}}h2{{break-after:avoid}}.table,figure{{break-inside:avoid}}}}</style></head>
<body><main><nav><strong>WALKER2D-V5 &nbsp; / &nbsp; PPO &nbsp; / &nbsp; PAIRED PILOT</strong><a href="AB-Replay.html">Interactive replay</a><a href="AB-Gait-Comparison.mp4">Video</a><a href="AB-Metrics.csv">Metrics CSV</a></nav>
<h1>How reward design changed the gait</h1>
<p class="lead">At 10 million steps, the gait-shaped policy completed {b['completion']} of 20 episodes and averaged {b['speed']:.2f} m/s against a 1.30 m/s target. Both feet were off the ground for {b['flight']:.1%} of the recorded steps, compared with {a['flight']:.1%} for the original policy.</p>
<h2>What changed with training?</h2>
<div class="key"><span class="a">A &nbsp; Original reward</span><span class="b">B &nbsp; Gait-shaped reward</span></div>
<div class="plots">{plots}</div>
<p class="note">Horizontal axes show millions of training steps per policy. Filled markers represent 20 evaluation episodes. Hollow markers represent five. Lines connect measured checkpoints. Both runs started from identical weights.</p>
<p>With the original reward, extending training from 2M to 10M steps increased mean speed from {scores[2000000]['A']['speed']:.2f} to {a['speed']:.2f} m/s. Time airborne stayed above 60% at every measured checkpoint in that interval. Under the shaped reward, mean absolute tilt fell from {scores[2000000]['B']['tilt']:.2f}° to {b['tilt']:.2f}°. Policy B moved more slowly and spent more time in contact with the ground.</p>
<p>Completion fluctuated. A finished all 20 episodes at 8M steps and {a['completion']} at 10M. B ended one of five episodes early at 7,004,800 steps. The data do not establish that the last checkpoint was optimal.</p>
<h2>Paired evaluations</h2>
<div class="table"><table><thead><tr><th>Training steps</th><th>Policy</th><th>Speed (m/s)</th><th>Airborne</th><th>Mean |tilt|</th><th>Switches/s</th><th>Full 8 s</th></tr></thead><tbody>{data}</tbody></table></div>
<p class="note">Mean speed averages signed forward displacement divided by duration across episodes. Airborne fraction and absolute trunk tilt pool all observed simulation steps. A switch counts a change in single-foot support, ignoring intervening double support or flight. Full 8 s counts episodes reaching the time limit without earlier failure.</p>
<h2>Design and limitations</h2>
<p>Each policy trained from scratch with CPU PPO, 128 environments, four simulation workers, and seed 42. A used the original Walker2d-v5 reward. B tracked smoothed forward speed, rewarded alternating support, and penalized tilt, oscillation, flight and prolonged support. Dynamics, observations, actions and termination conditions stayed fixed. Several reward terms changed together, so the comparison cannot isolate their individual effects.</p>
<p>Both policies ran deterministically in the original environment for evaluation. The same initial states were used for each pair, starting at seed 91000. Each episode lasted up to 1,000 steps of 0.008 s. These are repeated evaluations of one trained pair. Independent training seeds are needed to establish reproducibility. Foot contact alone cannot rule out sliding or establish human-like walking.</p>
<p>The replay uses separate demonstration episodes starting at seed 73000. Each avatar and skeleton share the simulated joint positions. The head and arms are decorative. The original Walker2d-v5 background shows a planar task. No 3D policy was trained in this comparison.</p>
<h2>Compute and verification</h2>
<p>Concurrent runs took {meta['A']['elapsed']/60:.1f} min for A and {meta['B']['elapsed']/60:.1f} min for B, including final evaluation. Across 3,132 update and startup samples, available system memory stayed at or above {min(x['availableGiB'] for x in mem):.2f} GiB out of {mem[0]['systemGiB']:.2f} GiB. Both jobs sampled the same physical memory pool.</p>
<p>Each policy and its normalization statistics were saved at 13 checkpoints. Both final models were reloaded before evaluation. The original policy at 2M matched the prior baseline on episode lengths, contact counts, distance and speed at the recorded precision for all 20 start seeds.</p>
<nav><strong>EXPERIMENT RECORDS</strong><a href="AB-Episodes.csv">Per-episode results</a><a href="AB-Training.csv">Training samples</a><a href="AB-records.zip">Model files and raw data</a></nav></main></body></html>"""
(dest/'AB-Results.html').write_text(s,encoding='utf8')

