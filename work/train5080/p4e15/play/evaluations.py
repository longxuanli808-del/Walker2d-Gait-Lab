"""Verify replay metrics against the same scored trials as the offline report."""
import hashlib
import json
import sys
from html import escape
from math import isclose
from pathlib import Path
from statistics import mean, median

import numpy as np

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY/'src'), str(STUDY.parent/'p4e12/src')]
import heel
import stride


def require(ok, message):
    if not ok:
        raise ValueError(message)


def trial_set(folder, queue, checkpoint, arm, level, held):
    steps = level * 1_000_000
    tag = 's37401-flight0-' + (str(steps) if arm else f'{level}M') + ('-hold' if held else '')
    s = queue['scores'][tag]
    base = folder/'diagnostics'/tag
    data = json.loads(base.with_suffix('.scores.json').read_bytes())
    meta = json.loads(base.with_suffix('.json').read_bytes())
    trace = base.with_suffix('.npz')
    start = 550000 if held else 462000
    trials = sorted(data['episodes'], key=lambda x:x['start'])
    require(data['label']==meta['label']==tag and meta['checkpoint']==checkpoint
            and meta['steps']==steps and meta['train_seed']==37401 and meta['group']=='flight0'
            and [x['start'] for x in trials]==meta['starts']==list(range(start, start+20)), tag)
    require(hashlib.sha256(trace.read_bytes()).hexdigest()==meta['sha256'], 'Trace changed at '+tag)
    valid = [x for x in trials if x['gait']]
    require(all((x['full'] and x['symptom'] is (x['unloaded']>.10) if x['gait'] else x['symptom'] is None)
                for x in trials), 'Unexpected flight label at '+tag)
    require(s['total']==20 and s['full']==sum(x['full'] for x in trials)
            and s['walking']==len(valid) and s['symptom_n']==sum(x['symptom'] for x in valid)
            and s['strict_walks']==len(valid)-s['symptom_n'], 'Score mismatch at '+tag)
    if valid:
        require(isclose(s['unloaded'],mean(x['unloaded'] for x in valid)), 'Mean flight mismatch at '+tag)
    else:
        require(s['unloaded'] is None, 'Missing walks must be unscored at '+tag)
    separations, toes = [], []
    with np.load(trace, allow_pickle=False) as z:
        for row in trials:
            key = str(row['start'])
            q = z['p'+key].astype('f8')
            require(q.shape==(1+row['steps'],9) and np.isfinite(q).all(), 'Invalid positions in '+tag)
            if len(q)>=126:
                feet, _ = stride._kinematics(q[:126])
                separations.append(float(np.abs(feet[:,0]-feet[:,1]).max())*100)
            if row['gait']:
                toes.append(heel.inspect(dict(row), q, z['f'+key])['persistent_toe'])
    n = len(valid)
    separation = f'{median(separations):.1f} cm' if separations else '—'
    if len(separations) < 20:
        separation += f' ({len(separations)}/20)'
    cells = [f"{s['full']}/20", f"{n}/20", f"{s['strict_walks']}/20", separation,
             f"{s['unloaded']:.2%}" if n else '—',
             f"{s['symptom_n']}/{n}" if n else '—',
             f"{sum(toes)}/{n}" if n else '—',
             f"{sum(x['fast_short'] for x in valid)}/{n}" if n else '—']
    return trials, cells


def build(folders, checkpoints, levels):
    queues = [json.loads((d/'queue.json').read_bytes()) for d in folders]
    require(all(q['status']=='done' for q in queues), 'Missing final evaluation')
    rows = []
    for held, m in [(True,10), *((False,n) for n in levels)]:
        original = None
        for arm, folder in enumerate(folders):
            trials, cells = trial_set(folder, queues[arm], checkpoints[arm][m*1_000_000], arm, m, held)
            if arm == 0:
                original = trials
            else:
                require(all(x['initial_hash']==y['initial_hash'] for x,y in zip(original,trials)),
                        'Mismatched evaluation starts')
                if m==6:
                    require(trials==original, 'Scores for the same 6M model differ')
            ident = f"score{arm}{m}{int(held)}"
            label = ('Original', 'Plan A')[arm]
            cells = ['Held-out' if held else 'Development',f'{label} · {m}M',*cells]
            html = ''.join('<td>'+escape(c)+'</td>' for c in cells)
            rows.append(f'<tr id="{ident}" class="arm{arm}">{html}</tr>')
    return f"""<section class="evaluation" aria-label="Walking evaluation">
    <h2>Walking and first steps</h2>
    <p>Each row covers the same 20 starts within a split. The 10M held-out starts were previously tested on the original policy. The replay uses a separate start. The table compares shared checkpoints only.</p>
    <div class="scroll"><table>
    <thead><tr><th>Starts</th><th>R0 policy</th><th>Full 8 s</th><th>Walks</th><th>Strict walks</th><th>First second</th><th>Mean flight</th><th>Excess flight</th><th>Persistent toe</th><th>Rapid steps</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div>
    <p><b>First second</b> shows the median of the largest fore–aft gaps between the foot centers in the first second of each trial. Only starts lasting at least one second contribute. A count in parentheses indicates fewer than 20 such starts. This measure is descriptive.</p>
    <p><b>Walks</b> must pass all gait checks and spend at most 20% of the scoring interval without support. Strict walks allow at most 10%. Mean flight averages the share of time without support across qualifying walks. Excess flight counts walks above 10%. A dash means no walk could be scored.</p>
    <p><b>Persistent toe</b> means at least one heel failed to lower within 2 cm of the ground for two consecutive loaded samples in at least 80% of its stances. Rapid steps require more than five steps per second with median foot placement below 30 cm.</p>
    <p>The R0 screen at 10M requires at least 16 qualifying walks in 20 held-out trials, with excess flight in at least 30% of those walks. Both policies use the original reward. The learning rate and the restart at 6M changed together, so this comparison cannot isolate the effect of the learning rate.</p>
    </section>"""
