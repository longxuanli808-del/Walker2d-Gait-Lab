"""Standalone, English-only snapshot of verified Walker2d candidate screens."""
from summaryb import process, cases, root, here, sha, res, dest
from datetime import datetime
from html import escape
from shutil import copyfile
import sys
import zipfile

titles = {'cadence':'Rapid support switching','impact':'High peak foot load'}
metric = {'cadence':'switch_hz','impact':'peak20_bw'}
terms = {'cadence':'More than 5 support switches per second',
         'impact':'Combined foot force above 4 body weights on a 20 ms moving average'}
fix = {
    'cadence':'Require a forward lead for the exchange bonus and penalize rapid changes of support.',
    'impact':'Increase the cost of lost contact, add a stability cost and penalize high three-tick mean foot loads.'
}
reasons = {
    'matched':'fewer than 10 matches', 'observed':'baseline below 30%',
    'resolved':'event persists above 10%', 'walking':'walking below 16/20'
}


def fmt(x,k):
    if x is None:
        return '—'
    if k in ('unloaded','minor','slip_fraction'):
        return f'{x:.1%}'
    suffix = {'switch_hz':' /s','peak20_bw':' BW','tilt_deg':'°'}.get(k,'')
    return f'{x:.2f}{suffix}'


def compare(row,key):
    return ' → '.join(fmt(row[a+'_matched_'+key],key) for a in ('R0','R1'))


def counts(row,key,n):
    if not n:
        return '—'
    return ' → '.join(f"{row[a+'_'+key]}/{n}" for a in ('R0','R1'))


def reason(row):
    if not row['matched']:
        return 'no valid matches'
    return ', '.join(message for k,message in reasons.items() if not row['gate_'+k])


def outcomes(rows):
    if not rows:
        return '<p>Waiting for the first scored pair.</p>'
    body = []
    for r in rows:
        c = r['case']
        mark = 'Pass' if r['passed'] else 'Miss'
        label = 'pass' if r['passed'] else 'miss'
        body.append(f"""<tr><th scope="row">{r['pair']:02d} · {titles[c]}<small>Training seed {r['seed']}</small></th>
        <td>{compare(r,'post_speed')}</td><td>{compare(r,metric[c])}</td>
        <td><strong>{counts(r,'hits',r['matched'])}</strong></td>
        <td>{counts(r,'walking',20)}</td>
        <td><b class="{label}">{mark}</b><small>{escape(reason(r))}</small></td></tr>""")
    return """<div class="scroll"><table><thead><tr><th>Pair</th><th>Speed · m/s</th>
        <th>Target metric</th><th>Events / matched</th><th>Walking / all</th><th>Pair screen</th>
        </tr></thead><tbody>"""+''.join(body)+'</tbody></table></div>'


def save(name,content):
    out = dest/name
    tmp = out.with_name(out.name+'.part')
    tmp.write_text(content,encoding='utf8')
    tmp.replace(out)
    copyfile(out,root/name)


def build():
    records,rows,metrics = process()
    complete = len(rows)==6
    accepted = sum(x=='QUALIFIED' for x in records['verdict'].values())
    main = f'{accepted} of 2 candidates qualified' if complete else f'{len(rows)} of 6 pairs checked'
    stamp = records['time'][:16].replace('T',' ')+' UTC'
    cards = []
    md = ['# Phase 4B · Reward repair histories','',main+' · '+stamp,'',
          'Read each arrow from the baseline (R0) to the proposed repair (R1). The targets were selected after examining Phase 4 data. Each candidate needs two passing 10M validation pairs. Pilot outcomes stay separate.','']
    for c in cases:
        runs = [r for r in rows if r['case']==c]
        decision = records['verdict'][c].capitalize()
        seen = [r for r in runs if r['stage']=='validation']
        card_status = f"{sum(r['passed'] for r in seen)} of {len(seen)} validation pairs passed" if seen else 'Validation pending'
        cards.append(f"""<article><small>{decision.upper()}</small><h3>{titles[c]}</h3>
            <div>{terms[c]}</div><p>{card_status}</p></article>""")
        md.extend([f'## {titles[c]} · {decision}','','**Event** — '+terms[c]+'.','',
                   '**Proposed change** — '+fix[c],''])
        if not runs:
            md.extend(['Waiting for the first scored pair.',''])
            continue
        for r in runs:
            outcome = 'Passed the pair screen.' if r['passed'] else 'Missed the pair screen ('+reason(r)+').'
            md.append(f"- Pair {r['pair']}, {r['stage']} seed {r['seed']}, {r['steps']//1_000_000}M steps per policy. "
                      f"Matched events {counts(r,'hits',r['matched'])}. Speed {compare(r,'post_speed')} m/s. "
                      f"Target metric {compare(r,metric[c])}. Walking passes {counts(r,'walking',20)}. {outcome}")
        md.extend(['','Other measures on the same matched starts','',
                   '| Seed | Switching rate | Peak 20 ms load | Unsupported time | Weaker foot share | Events with unsupported time >10% |',
                   '|---|---:|---:|---:|---:|---:|'])
        for r in runs:
            md.append(f"| {r['seed']} | {compare(r,'switch_hz')} | {compare(r,'peak20_bw')} | "
                      f"{compare(r,'unloaded')} | {compare(r,'minor')} | {counts(r,'events_with_lost_support',r['matched'])} |")
        md.append('')
    md.extend(['BW means body weight. The overlap counts use all matched starts in the denominator. '
               'Support switching gives an indirect signal of rapid stepping. Peak load can occur at any point in stance. '
               'These screens do not test recurrence after a later reward edit.',''])
    save('Repair-Histories.md','\n'.join(md))
    cost = sum(t['training_steps'] for t in metrics)//1_000_000
    mins = (datetime.fromisoformat(records['time'])-datetime.fromisoformat((res/'started.txt').read_text())).total_seconds()/60
    progress = 'Completed screen' if complete else 'Interim snapshot'
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Walker2d · Phase 4B repair screen</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;background:#f5f6f8;color:#13294b;font:15px/1.5 system-ui,sans-serif;max-width:1200px;padding:32px}}
header{{border-top:5px solid #ff5f05}}header>div{{display:flex;justify-content:space-between;color:#48617c;padding-top:14px;gap:12px;flex-wrap:wrap}}
h1{{font-size:clamp(28px,4vw,45px);margin:14px 0 0;line-height:1.15;letter-spacing:-1px}}p{{margin:.55em 0 1em;color:#455972}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(295px,1fr));gap:14px;margin:22px 0}}
article,.scroll,aside{{border:1px solid #dce2e8;border-radius:10px;background:white}}article,aside{{padding:19px}}
h2{{font-size:21px;margin:29px 0 11px}}h3{{font-size:21px;margin:6px 0}}article p{{margin:8px 0 0;font-size:14px}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;text-align:left;font-variant-numeric:tabular-nums;white-space:nowrap;font-size:14px}}
td,th{{padding:12px;border-bottom:1px solid #e5e9ee}}thead{{color:#fff;background:#13294b}}small{{display:block;font-size:12px;color:#516883;font-weight:500}}td small{{white-space:normal;min-width:86px}}article small{{font-weight:750;letter-spacing:1px}}.pass{{color:#086449}}.miss{{color:#a33c12}}
aside{{font-size:14px;margin-top:22px}}aside p:last-child{{margin-bottom:0}}footer{{margin-top:18px;color:#536278;font-size:13px}}
@media(max-width:620px){{body{{padding:16px}}main{{grid-template-columns:1fr}}}}
@media print{{body{{padding:0;font-size:11px}}td,th{{padding:4px 6px;font-size:10px}}article,aside{{padding:8px}}h1{{font-size:24px}}thead{{color:#13294b}}main{{grid-template-columns:repeat(2,1fr)}}.scroll{{overflow:visible}}table{{white-space:normal}}}}
</style>
<header><div><b>WALKER2D–V5 &nbsp; / &nbsp; 04B &nbsp; REPAIR SCREEN</b><span>{progress} · {stamp}</span></div>
<h1>{main}</h1><p>Each candidate needs two passing validation pairs. This experiment tests consistency across training seeds. A later experiment will be needed to test recurrence.</p></header>
<main>{''.join(cards)}</main>
<h2>Validation · 10 million steps per policy</h2>
<p>Each arrow reads from baseline (R0) to proposed repair (R1). Speed and target values average only the matched starts. Walking counts include all 20 starts.</p>
{outcomes([r for r in rows if r['stage']=='validation'])}
<h2>Pilot · 2 million steps per policy</h2>
<p>The pilots use separate training seeds and reset states. They do not count toward qualification.</p>
{outcomes([r for r in rows if r['stage']=='pilot'])}
<aside><b>What qualifies a pair?</b>
<p>Both policies must finish eight seconds with adequate load on at least 10 common starts. Their speeds must fall between 1.0 and 1.6 m/s and differ by at most 0.20 m/s on each match. The first second is excluded from measurement.</p>
<p>At least 30% of matched starts must show the event before repair and at most 10% afterward. At least 16 of all 20 starts must pass the general walking checks after repair. A policy may walk successfully by those checks and still exceed a new event threshold.</p>
<p>Support switches measure changes in the supporting foot. Inferring short strides requires further evidence. Peak load is the highest 20 ms average combined normal force in units of body weight (BW). This peak can occur anywhere during stance.</p>
<p>Thresholds were chosen using earlier Phase 4 data and fixed for this exploratory screen. Two training seeds per case limit generalization. Matching on achieved speed can exclude failed starts. The episode file retains all outcomes.</p></aside>
<footer>{cost}M training steps · {len(metrics)} policies · {len(metrics)*20} evaluations · {mins:.1f} min through the last scored pair · {min(x['min_available_GiB'] for x in metrics):.2f} GiB minimum observed available system RAM during training · CPU PPO</footer></html>"""
    save('Phase4B-Report.html', page)
    print('Built report',main)


def pack():
    for f in ['verify.py','README.md']:
        copyfile(here/f,root/f)
    files = [p for p in sorted(root.rglob('*')) if p.is_file() and p.name!='SHA256SUMS' and p.suffix!='.part']
    checklist = ''.join(sha(p.read_bytes())+'  '+p.relative_to(root).as_posix()+'\n' for p in files)
    (root/'SHA256SUMS').write_text(checklist,encoding='utf8')
    outfile = dest/'Phase4B-Records.zip'
    temporary = outfile.with_suffix('.zip.part')
    with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for f in files+[root/'SHA256SUMS']:
            z.write(f,f.relative_to(root).as_posix())
    with zipfile.ZipFile(temporary) as z:
        assert z.testzip() is None
        for f in files:
            assert sha(f.read_bytes())==sha(z.read(f.relative_to(root).as_posix()))
    temporary.replace(outfile)
    print(len(files),'files verified')


if __name__=='__main__':
    build()
    if 'pack' in sys.argv:
        pack()
