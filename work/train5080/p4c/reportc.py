"""Standalone, English-only snapshot of verified Walker2d candidate screens."""
from summaryc import process, cases, root, here, sha, res, dest, CRITERIA, read
from protocol import starts
from verifyc import floats, geometry
from datetime import datetime
from html import escape
from shutil import copyfile
import sys
import zipfile

titles = {'cadence':'Rapid support switching','impact':'High peak foot load'}
metric = {'cadence':'switch_hz','impact':'peak20_bw'}
terms = {'cadence':'More than 5 support switches per second',
         'impact':'Combined foot force above 4 body weights on a 20 ms moving average'}
shared = 'Reward alternating forward landings after a lifted swing and similar consecutive step lengths. Penalize persistent lead bias, unstable motion and high smoothed load. '
fix = {'cadence':shared+'Also penalize very high relative foot speed.',
       'impact':shared+'Give the high load penalty additional weight.'}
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


def lead_plot(r):
    start = starts(r['stage'],r['case'])[0]
    paths = []
    diag = res/'diagnostics'
    for arm in (0,1):
        trace = diag/f"s{r['seed']}-{r['case']}{arm}-{r['steps']//1_000_000}M.npz"
        episode = read(trace.with_suffix('.json'))['episodes'][0]
        assert episode['start']==start
        if not episode['full']:
            return f'<p>Start {start} ended early in one or both arms. The paired trace is omitted.</p>'
        with zipfile.ZipFile(trace) as z:
            positions = floats(z,'p'+str(start),(1001,9))
        paths.append(geometry(positions)[0])
    extent = max(20, 10*int(max(abs(v) for path in paths for v in path)*10+1))
    figure = ['<svg viewBox="0 0 920 213" role="img" aria-label="Signed separation of the foot centers after warmup">',
              '<rect x="58" y="17" width="830" height="78" fill="#fff3ea"/>',
              '<rect x="58" y="95" width="830" height="78" fill="#e6f2fb"/>']
    for t in range(8):
        x = 58+t*830/7
        figure.append(f'<path d="M{x:.1f} 17V173" stroke="#d6e0eb"/>'
                      f'<text x="{x:.1f}" y="199" text-anchor="middle">{t+1} s</text>')
    for dy, label in [(-78,f'+{extent}'), (0,'0'),(78,f'−{extent}')]:
        y = 95 + dy
        figure.append(f'<path d="M58 {y}H888" stroke="#7a8da4"/>'
                      f'<text x="47" y="{y+5}" text-anchor="end">{label}</text>')
    for path,col in zip(paths,('#155bb3','#bf4300')):
        pts=' '.join(f'{58+i*830/875:.1f},{95-v*7800/extent:.1f}' for i,v in enumerate(path))
        figure.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
    return f"""<div class="plot"><div><b>Foot center separation · cm</b>
    <b style="color:#155bb3">R0 · Baseline</b><b style="color:#bf4300">R1 · Proposed repair</b></div>
    <small>Example only · First fixed start {start}. Above zero, the right foot leads. Below zero, the left foot leads.</small>
    {''.join(figure)}</svg></div>"""


def side_table(r):
    def fmt_side(arm,k):
        n = r[f'{arm}_observations_{k}']
        if not n:
            return '—'
        x = r[f'{arm}_mean_{k}']
        value = f'{x:.1%}' if k.endswith('ahead') else f'{x*100:.1f} cm'
        return value if n==20 else f'{value} ({n}/20)'
    cells=[]
    for label,a,b in [('Time ahead','right_ahead','left_ahead'),
                      ('Median forward placement','step_r','step_l'),
                      ('Median peak clearance','clear_r','clear_l')]:
        vals = ''.join('<td>'+fmt_side(arm,k)+'</td>' for arm in ('R0','R1') for k in (a,b))
        cells.append(f'<tr><th scope="row">{label}</th>{vals}</tr>')
    return f"""<div class="scroll"><table><thead><tr><th>Across starts</th><th>R0 right</th><th>R0 left</th><th>R1 right</th>
    <th>R1 left</th></tr></thead><tbody>{''.join(cells)}</tbody></table></div>
    <p>These are averages of measured episode values. Counts in parentheses mark fewer than 20 measurements.
    A dash means no measurement. A negative placement means the landing foot was behind.</p>"""


def check_table(r):
    body=[]
    for key,(name,rule) in CRITERIA.items():
        a,b=[r[arm+'_passes_'+key] for arm in ('R0','R1')]
        def style(n):
            return f'<b class="miss">{n}</b>' if n else '0'
        body.append(f'<tr><th scope="row">{escape(name)}</th><td>{a}</td><td>{style(20-a)}</td>'
                    f'<td>{b}</td><td>{style(20-b)}</td><td>{escape(rule)}</td></tr>')
    a,b=[r[k+'_legacy_passes'] for k in ('R0','R1')]
    return f"""<details open><summary>Pair {r['pair']} · {titles[r['case']]} · {r['stage'].title()} {r['seed']}</summary>
    <p>Former walking checks passed on {a}/20 baseline and {b}/20 repair starts. The revised totals are {counts(r,'walking',20)}.
    R1 held the right foot ahead throughout {r['R1_always_right']} complete trials and the left throughout {r['R1_always_left']}.</p>
    {lead_plot(r)}
    {side_table(r)}
    <div class="scroll"><table class="checks"><thead><tr><th>Criterion</th><th>R0 pass</th><th>R0 miss</th>
    <th>R1 pass</th><th>R1 miss</th><th>Requirement per trial</th></tr></thead>
    <tbody>{''.join(body)}</tbody></table></div></details>"""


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
    md = ['# Phase 4C · Reward repair histories','',main+' · '+stamp,'',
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
<title>Walker2d · Phase 4C repair screen</title>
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
details{{margin-top:18px}}summary{{font-weight:680;cursor:pointer}}.checks td:last-child{{white-space:normal;min-width:250px}}.checks td,.checks th{{padding:8px 10px}}.checks tr:last-child{{background:#ebf3fa}}a{{color:#15559e}}
.plot{{margin-bottom:10px;padding:14px;border-radius:10px;border:1px solid #dce2e8;background:white}}
.plot div{{display:flex;gap:5px 18px;flex-wrap:wrap}}.plot svg{{display:block;width:100%;max-width:960px;margin:4px auto 0;fill:#354b66;font-size:15px}}
</style>
<header><div><b>WALKER2D–V5 &nbsp; / &nbsp; 04C &nbsp; REPAIR SCREEN</b><span>{progress} · {stamp}</span></div>
<h1>{main}</h1><p>Each candidate needs two passing validation pairs. This experiment tests consistency across training seeds. A later experiment will be needed to test recurrence.</p></header>
<main>{''.join(cards)}</main>
<h2>Validation · 10 million steps per policy</h2>
<p>Each arrow reads from baseline (R0) to proposed repair (R1). Speed and target values average only the matched starts. Walking counts include all 20 starts.</p>
{outcomes([r for r in rows if r['stage']=='validation'])}
<h2>Pilot · 2 million steps per policy</h2>
<p>The pilots use separate training seeds and reset states. They do not count toward qualification.</p>
{outcomes([r for r in rows if r['stage']=='pilot'])}
<h2>Walking checks by pair</h2>
<p>Each arm has 20 starts. A miss includes incomplete episodes. Several checks can fail on the same start.
The final row requires all checks to pass together. Low foot clearance alone cannot establish sustained sliding.</p>
<p><a href="Phase4C-Checks.csv">Pass and failure counts</a> · <a href="Phase4C-Episodes.csv">Episode measures</a> ·
<a href="Phase4C-Pairs.csv">Pair summaries</a> · <a href="Phase4C-Compute.csv">Compute log</a> ·
<a href="Repair-Histories.md">Reward changes</a></p>
{''.join(check_table(r) for r in rows)}
<aside><b>What qualifies a pair?</b>
<p>Both policies must finish eight seconds with adequate load on at least 10 common starts. Their speeds must fall between 1.0 and 1.6 m/s and differ by at most 0.20 m/s on each match. The first second is excluded from measurement.</p>
<p>At least 30% of matched starts must show the event before repair and at most 10% afterward. At least 16 of all 20 starts must pass all walking checks after repair. Each trial requires adequate progression and mean foot load of at least half a body weight.</p>
<p>Support switches measure changes in the supporting foot. Inferring short strides requires further evidence. Peak load is the highest 20 ms average combined normal force in units of body weight (BW). This peak can occur anywhere during stance.</p>
<p>Each step measures the signed distance between foot centers at the new foot’s strike. Lead changes track reversals in which foot moves ahead. Foot clearance uses the lowest part of the simulated foot. The slip test requires motion above 0.2 m/s for at least 80 ms after the first 20 ms of contact.</p>
<p>These thresholds are exploratory and specific to this simulator. Passing the checks cannot establish natural human walking. Two training seeds per case limit generalization. Matching on achieved speed can exclude failed starts. The episode file retains all outcomes.</p></aside>
<footer>{cost}M training steps · {len(metrics)} policies · {len(metrics)*20} evaluations · {mins:.1f} min through the last scored pair · {min(x['min_available_GiB'] for x in metrics):.2f} GiB minimum observed available system RAM during training · CPU PPO</footer></html>"""
    save('Phase4C-Report.html', page)
    print('Built report',main)


def pack():
    for f in ['verifyc.py']:
        copyfile(here/f,root/f)
    (root/'README.md').write_text('''# Phase 4C · Walker2d-v5

Open Phase4C-Report.html for the latest verified snapshot. The header records the number of completed pairs or the final decision. Only completed pairs are included.

For an offline check, extract the entire archive. From that directory run `python3 -B verifyc.py .` with Python 3.10 or later. The verifier reconstructs the gait and force metrics from stored poses and forces with the Python standard library. It checks episode records, paired sample counts and verdicts. It never loads a policy or executes archived training code. SHA256SUMS records archive file hashes.

- Phase4C-Checks.csv records each check, its threshold, passes, misses and missed reset IDs per arm. Incomplete trials count as misses. Multiple criteria can fail together.
- Phase4C-Episodes.csv retains every start and failed criterion. Empty measures are unavailable. Forward placements and clearances use metres. A negative placement is a landing behind the other foot. Time shares and asymmetry are fractions. Step asymmetry is undefined if either side lacks a positive median. The 3% and 10% contact sensitivity columns describe the legacy screen only.
- Phase4C-Pairs.csv reports candidate events among matched starts. The matched columns use both arms’ common full, eligible, pace-compatible starts. The mean and observations columns summarize available stride measurements per arm across the evaluation starts. The legacy counts retain the previous walking definition.
- Phase4C-Compute.csv records elapsed training time and resource samples separately per arm. Concurrent job durations overlap.

The first second of each 8 s episode is excluded from scoring. Foot force is sampled at 500 Hz, position at 125 Hz. The alternating lead, step placement, symmetry and clearance checks are separate from alternating weight bearing. Their engineering thresholds are exploratory. These experiments do not establish recurrence after a later reward edit.
''', encoding='utf8')
    files = [p for p in sorted(root.rglob('*')) if p.is_file() and p.name!='SHA256SUMS' and p.suffix!='.part']
    checklist = ''.join(sha(p.read_bytes())+'  '+p.relative_to(root).as_posix()+'\n' for p in files)
    (root/'SHA256SUMS').write_text(checklist,encoding='utf8')
    outfile = dest/'Phase4C-Records.zip'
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
