"""Generate a standalone English results sheet from checked pair summaries."""
from summary4 import *
from datetime import datetime
import shutil
titles={'lean':'Forward lean','flight':'Lost support','load':'Load imbalance'}
metric={'lean':'signed_mean_deg','flight':'unloaded','load':'minor'}
terms={'lean':'Mean forward tilt > 10°','flight':'No effective support > 10% of time','load':'Lighter foot carries < 30% of impulse'}
fix={'lean':'Add the torso angle and stability costs to speed, support and exchange shaping.',
'flight':'Add support, exchange and stability terms to speed and posture shaping. Scale the support term by 1.25.',
'load':'Add support exchange shaping and a penalty for persistent differences in foot contact time to speed, posture, support and stability.'}
def fmt(x,k):
    if x is None:return '—'
    return f'{x:.2f}' if k=='post_speed' else f'{x:.1f}°' if k=='signed_mean_deg' else f'{x:.1%}'
def compare(r,k):
    return ' → '.join(fmt(r[a+'_matched_'+k],k) for a in ['R0','R1'])
def tab(rows):
    body=[]
    for r in rows:
        n=r['matched'];c=r['case'];ok=r['passed']
        reason=[v for k,v in [('matched','too few matches'),('observed','rare baseline event'),('resolved','event persists'),('walking','walking below 16/20')] if not r['gate_'+k]]
        if not n:reason=['no valid matches']
        events=f"{r['R0_hits']}/{n} → {r['R1_hits']}/{n}" if n else '—'
        label='Pass' if ok else 'Miss'
        body.append(f"""<tr><th>{titles[c]}<small>Seed {r['seed']}</small></th><td>{compare(r,'post_speed')}</td>
        <td>{compare(r,metric[c])}</td><td><b>{events}</b></td>
        <td>{r['R0_walking']}/20 → {r['R1_walking']}/20</td><td><b class="{'yes' if ok else 'no'}">{label}</b><small>{', '.join(reason)}</small></td></tr>""")
    if not body:return '<p>No completed pairs yet.</p>'
    return """<div class="scroll"><table><thead><tr><th>Case</th><th>Speed · m/s</th><th>Target metric</th><th>Events / matched</th><th>Walking / all</th><th>Pair screen</th></tr></thead><tbody>"""+''.join(body)+'</tbody></table></div>'
def build():
    records,rows,metrics=process()
    v=records['verdict']
    complete=len(rows)==9
    accepted=sum(x=='QUALIFIED' for x in v.values())
    main=f'{accepted} of 3 candidates qualified' if complete else f'{len(rows)} of 9 pairs checked'
    cards=[];md=['# Reward repair histories','', 'The R0 and R1 proposals were fixed together before the run. Each pair was trained from scratch. Validation decisions use both 10M pairs. The 2M pilot is descriptive.','']
    for c in cases:
        runs=[r for r in rows if r['case']==c]
        decision=v[c].capitalize()
        accepted_here=sum(r['passed'] for r in runs if r['stage']=='validation')
        seen=sum(r['stage']=='validation' for r in runs)
        card_status=f'{accepted_here} of {seen} validation pairs passed' if seen else 'Validation pending'
        cards.append(f'<article><small>{decision.upper()}</small><h3>{titles[c]}</h3><div>{terms[c]}</div><p>{card_status}</p></article>')
        md.extend(['## '+titles[c]+' · '+decision,'',f"**Signal** — {terms[c]}.", '',f"**Proposed change** — {fix[c]}",''])
        for r in runs:
            n=r['matched']
            events=f"{r['R0_hits']}/{n} to {r['R1_hits']}/{n}" if n else 'unavailable'
            md.extend([f"- {r['stage'].capitalize()} seed {r['seed']}, {r['steps']//1000000}M steps per policy. Matched events {events}. Matched speeds {compare(r,'post_speed')} m/s. Target metric {compare(r,metric[c])}. Walking passes {r['R0_walking']}/20 → {r['R1_walking']}/20. Failed gates {', '.join(k[5:] for k in r if k.startswith('gate_') and not r[k]) or 'none'}."])
        md.extend(['','Check for accompanying changes in motion on the same matched starts.','', '| Seed | Signed tilt | Unsupported time | Weaker foot |','|---|---:|---:|---:|'])
        for r in runs:md.append(f"| {r['seed']} | {compare(r,'signed_mean_deg')} | {compare(r,'unloaded')} | {compare(r,'minor')} |")
        md.extend(['',''])
    out=dest/'Repair-Histories.md';out.write_text('\n'.join(md));copyfile(out,root/out.name)
    cost=sum(t['training_steps'] for t in metrics)//1000000
    mins=(datetime.fromisoformat(records['time'])-datetime.fromisoformat((res/'started.txt').read_text())) .total_seconds()/60
    progress='Completed screen' if complete else 'Interim snapshot'
    header='Qualified candidates can enter the recurrence study.' if accepted else 'A candidate needs two passing validation pairs before recurrence testing.'
    s=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Walker2d · Phase 4 repair screen</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;background:#f5f6f8;color:#13294b;font:15px/1.5 system-ui,sans-serif;max-width:1170px;padding:32px}}
header{{border-top:5px solid #ff5f05}}header>div{{display:flex;justify-content:space-between;color:#48617c;padding-top:14px;gap:12px;flex-wrap:wrap}}
h1{{font-size:clamp(28px,4vw,45px);margin:14px 0 0;line-height:1.15;letter-spacing:-1px}}p{{margin:.55em 0 1em;color:#455972}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:14px;margin:22px 0}}
article,.scroll,aside{{border:1px solid #dce2e8;border-radius:10px;background:white}}article,aside{{padding:19px}}
h2{{font-size:21px;margin:29px 0 11px}}h3{{font-size:21px;margin:6px 0}}article p{{margin:8px 0 0;font-size:14px}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;text-align:left;font-variant-numeric:tabular-nums;white-space:nowrap;font-size:14px}}
td,th{{padding:12px 15px;border-bottom:1px solid #e5e9ee}}thead{{color:#fff;background:#13294b}}small{{display:block;font-size:12px;color:#516883;font-weight:500}}article small{{font-weight:750;letter-spacing:1px}}.yes{{color:#086449}}.no{{color:#a33c12}}
aside{{font-size:14px;margin-top:22px}}aside p:last-child{{margin-bottom:0}}footer{{margin-top:18px;color:#536278;font-size:13px}}@media(max-width:620px){{body{{padding:16px}}}}@media print{{body{{padding:0;font-size:11px}}td,th{{padding:4px 6px;font-size:10px}}article,aside{{padding:8px}}thead{{color:#13294b}}main{{grid-template-columns:repeat(3,1fr)}}.scroll{{overflow:visible}}table{{white-space:normal}}}}
</style><header><div><b>WALKER2D–V5 &nbsp; / &nbsp; 04 &nbsp; REPAIR SCREEN</b><span>{progress} · {records['time'][:16].replace('T',' ')} UTC</span></div>
<h1>{main}</h1><p>{header} This experiment tests whether each proposed fix holds across training seeds. Recurrence after a later edit remains untested.</p></header>
<main>{''.join(cards)}</main>
<h2>Validation · 10 million steps per policy</h2>
<p>Each arrow reads from baseline (R0) to proposed repair (R1). The speed and target columns average only matched starts. The walking column keeps all 20 starts.</p>
{tab([r for r in rows if r['stage']=='validation'])}
<h2>Pilot · 2 million steps per policy</h2>
<p>Pilot runs use separate training seeds and resets. They never count toward qualification.</p>
{tab([r for r in rows if r['stage']=='pilot'])}
<aside><b>How to read the screen</b>
<p>For each seed, at least 10 of 20 paired starts must finish eight seconds with adequate load, both speeds between 1.0 and 1.6 m/s, and a speed gap no greater than 0.20 m/s. Both rewards target 1.30 m/s. The first second is excluded from gait measurements.</p>
<p>A pair passes when at least 30% of matched starts show the target event before repair, at most 10% show it after repair, and the repaired policy passes all walking checks on at least 16 of 20 starts. We require both validation pairs to pass. The resets measure variability within a policy. Each case has two independent validation training seeds.</p>
<p>Forward lean is signed. The walking check also limits the mean magnitude of tilt. Lost support means neither foot meets the force and duration criteria. Load imbalance uses vertical impulse. Several signs can co-occur. Each prespecified reward pair is evaluated only for its assigned target.</p>
<p>These are three designed reward comparisons in one simulator. Matching on achieved speed can exclude unsuccessful starts. See the episode data for all outcomes. This experiment alone cannot establish reward hacking or a benefit from providing repair history.</p></aside>
<footer>{cost}M training steps · {len(metrics)} policies · {len(metrics)*20} evaluations · {mins:.1f} min through last scored pair · {min(x['min_available_GiB'] for x in metrics):.2f} GiB minimum observed available system RAM during training · CPU PPO</footer></html>"""
    page=dest/'Phase4-Report.html';page.write_text(s);copyfile(page,root/page.name)
    print('Built report',main)
def pack():
    for f in ['verify4.py','README.md']:copyfile(here/f,root/f)
    files=[p for p in sorted(root.rglob('*')) if p.is_file() and p.name!='SHA256SUMS']
    checklist=''.join(sha(p.read_bytes())+'  '+p.relative_to(root).as_posix()+'\n' for p in files)
    (root/'SHA256SUMS').write_text(checklist)
    with zipfile.ZipFile(dest/'Phase4-Records.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for f in files+[root/'SHA256SUMS']:z.write(f,f.relative_to(root).as_posix())
    with zipfile.ZipFile(dest/'Phase4-Records.zip') as z:
        assert z.testzip() is None
        for f in files:assert sha(f.read_bytes())==sha(z.read(f.relative_to(root).as_posix()))
    print(len(files),'files verified')
if __name__=='__main__':
    build()
    if 'pack' in sys.argv:pack()
