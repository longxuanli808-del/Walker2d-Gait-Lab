"""Render the retrospective gait audit as an offline English reference."""
from audit_stride import collect,summarize,DEST
rows=summarize(collect())
names={'load':'Uneven loading','lean':'Forward lean','flight':'Lost support','cadence':'Fast stepping','impact':'Foot load'}
def table(part):
    lines=['''<div class="scroll"><table><thead><tr><th>Pair · Target</th><th>Seed</th><th>Arm</th><th>Full<br>trials</th><th>Prior gait<br>passes</th><th>Right foot<br>ahead</th><th>Lead<br>misses</th><th>Step<br>misses</th><th>Lift<br>misses</th><th>Strike R<br>cm</th><th>Strike L<br>cm</th></tr></thead><tbody>''']
    for r in part:
        def cm(k):
            a=r['avg_'+k+'_placement_cm']
            return '—' if a is None else f'{a:+.1f}'
        vals=(str(r['pair'])+' · '+names[r['case']],r['seed'],r['arm'],r['full'],r['original_gait_pass'],f"{r['right_ahead_pct']:.1f}%",r['lead_fail'],r['symmetry_fail'],r['clearance_fail'],cm('right'),cm('left'))
        cells=['<td'+(' class="issue"' if i in (6,7,8) and v else '')+'>'+str(v)+'</td>' for i,v in enumerate(vals)]
        lines.append('<tr>' + ''.join(cells) + '</tr>')
    return ''.join(lines)+'</tbody></table></div>'
page='''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Foot placement audit · Walker2d</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;color:#13294b;background:#f3f6fa;max-width:1140px;margin:25px auto;padding:0 18px}header,small{font-size:13px;color:#4c617c}header{font-weight:700;letter-spacing:.08em}section{margin:16px 0;background:white;border:1px solid #d8e1eb;border-radius:14px;padding:18px}
h1,h2,p{margin:0 0 10px}h1{font-size:clamp(25px,3vw,34px);line-height:1.2;margin-top:7px;letter-spacing:-.025em}h2{font-size:20px}a{color:#12579e}nav{display:flex;flex-wrap:wrap;gap:10px 22px;font-size:14px}
.scroll{overflow:auto;margin:14px 0}table{border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}td,th{padding:7px;text-align:right;border-bottom:1px solid #e0e8f0}td:first-child,th:first-child{text-align:left}th{color:#fff;background:#13294b}tr:nth-child(even){background:#f3f7fb}.issue{font-weight:650;color:#943c0b}ul{padding-left:20px}li{margin:6px 0}
</style>
<header>WALKER2D-V5 &nbsp; / &nbsp; PHASE 4C &nbsp; / &nbsp; RETROSPECTIVE CHECK</header>
<h1>Which policies actually alternate their steps?</h1>
<p>Six of the nine Phase 4 proposals missed the alternating lead criterion on every start. Pairs 2, 6 and 7 changed which foot was ahead reliably but missed the placement and clearance checks. All 180 proposed-repair episodes missed at least one of the three additional checks.</p>
<nav><a href="Historical-Stride-Pairs.csv">Download arm summaries</a><a href="Historical-Stride-Episodes.csv">Download trial data</a><a href="../Phase4/Pair9-Foot-Lead.html">Inspect Pair 9 traces</a></nav>
<section><h2>Phase 4 · Nine pairs</h2>
<p>In Pair 9 the right foot stayed ahead in every recorded sample for R1. Pair 5 R0 had the opposite pattern. Most other policies crossed at least briefly. Failure of the lead check can also reflect infrequent or brief overtaking.</p>
<p><small>Each policy had 20 evaluation starts. Columns marked “misses” count full episodes failing each new check. They can overlap. The right-foot percentage measures position over time. The last columns show the average of episode median placements at weight-bearing strikes. Negative values indicate a foot landing behind the other foot.</small></p>''' + table(rows[:18]) + '''
<small>R0 is the baseline. R1 is the proposed repair. Pairs 1–3 trained for 2 million steps per policy. Pairs 4–9 trained for 10 million. Pair 8 R0 ended early twice. Its two incomplete runs count against the original gait result and are omitted from the placement measurements.</small></section>
<section><h2>Phase 4B · Two pilots</h2><p>These additional pilots each used 2 million steps per policy. The earlier impact screen passed in R1, but the right foot led for 99.1% of recorded samples. A dash indicates no complete measured strike for that foot.</p>''' + table(rows[18:]) + '''</section>
<section><h2>How to read these checks</h2>
<p>All measurements use the last seven seconds of each complete eight-second episode. The simulator recorded joint positions at 125 Hz and foot loads at 500 Hz. The checks are exploratory, developed after viewing the earlier results. The original verdicts remain on record.</p>
<ul>
<li><b>Lead.</b> Each foot must lead for at least 25% of the samples. At least seven changes must occur between opposite leads of at least 10 cm, each lasting at least 40 ms.</li>
<li><b>Step.</b> Each side needs three or more measured strikes. At least 75% must place its foot center at least 10 cm ahead of the opposite foot, with a median of at least 15 cm. The absolute difference between the medians must be at most 25% of their mean. A nonpositive median fails the screen before calculating a ratio.</li>
<li><b>Lift.</b> The lowest point of each foot capsule must clear the ground by at least 1 cm during 75% of its swings and have a median peak clearance of at least 2 cm. Low clearance alone cannot establish sustained ground sliding.</li>
<li><b>Strike detection.</b> Support starts at 5% of body weight. The detector drops bursts below 8 ms in duration, bridges interruptions shorter than 40 ms and requires at least 20 ms of stance. It uses only complete swings between successive stances of the same foot.</li>
</ul>
<p>Of 180 Phase 4 R1 episodes, 118 had at least one nonpositive median placement. Of the 62 with two positive medians, 58 exceeded the 25% asymmetry threshold. A placement failure alone cannot identify a specific cause.</p>
<small>Source runs p4walk01 and p4b01. Trial counts summarize repeated initial states within trained policies. They should not be treated as independent training replications. These task-specific limits have no clinical interpretation.</small></section></html>'''
assert page.count('<tr>')==24
(DEST/'Historical-Stride-Audit.html').write_text(page,encoding='utf-8')
print(len(page),'characters')
