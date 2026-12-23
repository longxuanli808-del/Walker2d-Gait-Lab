"""Check the aggregate labels against saved trial records and match trial starts."""
import json
from html import escape
from math import isclose
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from report14 import summarize, trials as verified_trials


def require(ok, message):
    if not ok:
        raise ValueError(message)


def trial_set(folder, scores, arm, step, held):
    tag = f's37401-flight{arm}-{step}M' + ('-hold' if held else '')
    s = scores[tag]
    data = json.loads((folder/'diagnostics'/(tag+'.scores.json')).read_bytes())
    start = 550000 if held else 462000
    trials = sorted(data['episodes'], key=lambda x:x['start'])
    require(data['label']==tag and [x['start'] for x in trials]==list(range(start, start+20)), tag)
    valid = [x for x in trials if x['gait']]
    require(all((x['symptom'] is (x['unloaded']>.10) if x['gait'] else x['symptom'] is None)
                for x in trials), 'Unexpected flight label at '+tag)
    require(s['total']==20 and s['full']==sum(x['full'] for x in trials)
            and s['walking']==len(valid) and s['symptom_n']==sum(x['symptom'] for x in valid)
            and s['strict_walks']==len(valid)-s['symptom_n'], 'Score mismatch at '+tag)
    if valid:
        require(isclose(s['unloaded'],mean(x['unloaded'] for x in valid)), 'Mean flight mismatch at '+tag)
    else:
        require(s['unloaded'] is None, 'Missing walks must be unscored at '+tag)
    return trials, s


def matches(first, second):
    require(all(x['start']==y['start'] and x['initial_hash']==y['initial_hash']
                for x,y in zip(first,second)), 'Different initial states')
    return [(x,y) for x,y in zip(first,second)
            if x['gait'] and y['gait'] and abs(x['post_speed']-y['post_speed'])<=.20]


def build(folders, levels):
    queues = [json.loads((d/'queue.json').read_bytes()) for d in folders]
    require(all(q['status']=='done' for q in queues), 'Missing final evaluation')
    rows = []
    for held in (True, False):
        for m in levels:
            if held and m not in (2,10):
                continue
            pair = [trial_set(folder,queues[a]['scores'],a,m,held) for a,folder in enumerate(folders)]
            aligned = matches(pair[0][0],pair[1][0])
            for arm,(_,s) in enumerate(pair):
                n = s['walking']
                split = 'Held-out' if held else 'Development'
                args = split, f'R{arm}', m
                secondary = summarize(*args, verified_trials(folders[arm], *args))
                require(n == secondary['walking'], 'Gait labels differ in the heel analysis')
                toe_n = secondary['toe_scored']
                toe = f"{secondary['persistent_toe']}/{toe_n}" if toe_n else '—'
                rapid = f"{secondary['rapid_short']}/{n}" if n else '—'
                events = f"{s['symptom_n']}/{n}" if n else 'Unscored'
                avg = f"{s['unloaded']:.2%}" if n else '—'
                affected = f"{sum(p[arm]['symptom'] for p in aligned)}/{len(aligned)}" if aligned else 'No pairs'
                ident = f"score{arm}{m}{int(held)}"
                cells = ['Held-out' if held else 'Development',f'R{arm} · {m}M',f"{s['full']}/20",
                         f"{n}/20",f"{s['strict_walks']}/20",avg,events,toe,rapid,affected]
                html = ''.join('<td>'+escape(c)+'</td>' for c in cells)
                rows.append(f'<tr id="{ident}" class="arm{arm}">{html}</tr>')
    intro = ('The main comparison uses 10M steps per policy. Both policies used the same training seed. '
             'The R0 extension was added after the R1 results were known. The held-out starts are the same ones used in Phase 4E.13.'
             if 10 in levels else 'Playback test using the archived 2M pair.')
    criteria = ('<p>To support a repair at 10M, both policies need at least 16 walks in the held-out trials '
                'and R1 needs at least 16 strict walks. At least 30% of R0 walks must show excess flight. '
                'At least 10 pairs must qualify. Within those pairs, '
                'at least 30% of R0 walks and at most 10% of R1 walks must show excess flight.</p>'
                if 10 in levels else '')
    return f"""<section class="evaluation" aria-label="Walking evaluation">
    <h2>Walking evaluation</h2>
    <p>{intro}</p>
    <div class="scroll"><table>
    <thead><tr><th>Starts</th><th>Policy</th><th>Full 8 s</th><th>Walks</th><th>Strict walks</th><th>Mean flight</th><th>Excess / walks</th><th>Persistent toe</th><th>Rapid steps</th><th>Excess / pairs</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div>
    <p>Each row covers 20 starts. The replay uses a separate preview start. Walks pass all gait checks and allow up to 20% unsupported time. Strict walks allow up to 10%. Excess flight means more than 10% unsupported time. Mean flight is the average share of time without support across passing walks.</p>
    <p>The last column counts excess flight only when both policies pass the walking checks from the same starting state and their speeds differ by at most 0.20 m/s. Failed walks remain in the 20 starts. A dash means that no walk could be scored.</p>
    <p>Persistent toe and rapid steps are separate observations on eligible walks. Persistent toe means that at least one heel failed to lower within 2 cm of the ground for two consecutive loaded samples in at least 80% of its stances. Rapid steps require more than five steps per second with median foot placement below 30 cm. Neither measure changes the flight verdict.</p>
    {criteria}
    </section>"""
