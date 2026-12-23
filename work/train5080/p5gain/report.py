"""Local, read-only analysis of the paired Rapid gain probes."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

DEST = Path(__file__).resolve().parents[3] / 'outputs/Train5080/Phase5-Gain'
ARCHIVE = DEST.parent / 'Phase5-Extend/Rapid-Variant'
STARTS = list(range(62010000, 62010020))
GAINS = (100, 125, 150, 200)
ORDERS = ('Slow first', 'Fast first')


def read(path):
    return json.loads(path.read_bytes())


def check(condition, message):
    if not condition:
        raise ValueError(message)


def export(name, rows):
    with (DEST / name).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def average(rows, key):
    return mean(x[key] for x in rows) if rows else None


def fmt(value):
    return '—' if value is None else f'{value:.4f}'


def extract():
    old = read(ARCHIVE / 'score.json')['rows']
    hashes = {r['start']:r['initial_hash'] for r in old}
    trials = []
    for g in GAINS:
        for panel in ('a', 'b'):
            folder = DEST / f'g{g}-{panel}'
            score = read(folder / 'score.json')
            windows = read(folder / 'windows.json')
            rows = score['rows']
            expected = STARTS if panel == 'a' else STARTS[::-1]
            check(score['track'] == 'Rapid' and score['commands'] is True, folder)
            check([x['start'] for x in rows] == expected, folder)
            check([x['order'] for x in rows] == [0,1]*10, folder)
            check(sum(x['joint'] for x in rows) == score['joint'], folder)
            if g == 100 and panel == 'a':
                check(rows == old, 'The 1× replay differs from the archived assessment')
            for r in rows:
                start = r['start']
                check(r['initial_hash'] == hashes[start], f'Unmatched start {start}')
                valid = r['gait']
                kept = valid and r['symptom'] is False
                passing = valid and r['mae_m_s'] <= .15 and r['response_m_s'] >= .15
                check((r['maintained'],r['tracking'],r['joint']) ==
                      (kept, passing, kept and passing), f'Measurement mismatch {start}')
                sample = dict(gain=g/100, panel=panel, start=start, order=ORDERS[r['order']],
                              seconds=r['seconds'], full=r['full'], terminated=r['terminated'],
                              walking=valid, gait_detail=r['reason'],
                              rapid_short_steps=r['symptom'] if valid else None,
                              maintained=kept, tracking=passing, joint=r['joint'],
                              mae_m_s=r['mae_m_s'], gap_m_s=r['response_m_s'])
                for span, block in [('overall',slice(None)),('first',slice(0,5)),('second',slice(5,10))]:
                    slow = fast = gap = None
                    if r['full']:
                        w = windows[str(start)]
                        for cmd in ('slow','fast'):
                            check(len(w[cmd]) == 10 and all(map(math.isfinite, w[cmd])), folder)
                        slow, fast = mean(w['slow'][block]), mean(w['fast'][block])
                        gap = fast - slow
                        if span == 'overall':
                            check(math.isclose(gap, r['response_m_s'], abs_tol=1e-10), folder)
                    sample.update({f'{k}_{span}_m_s':v for k,v in
                                   [('slow',slow),('fast',fast),('gap',gap)]})
                trials.append(sample)
    check(len({(x['gain'],x['start'],x['order']) for x in trials}) == len(trials) == 160,
          'Duplicate or missing paired order')
    return trials


def summarize(trials):
    table, timing, split, counts = [], [], [], []
    baseline = {(x['start'],x['order']) for x in trials if x['gain']==1 and x['walking']}
    for g in GAINS:
        arm = [x for x in trials if x['gain']==g/100]
        valid = [x for x in arm if x['walking']]
        now = {(x['start'],x['order']) for x in valid}
        passed = [{x['start'] for x in arm if x['joint'] and x['order']==o} for o in ORDERS]
        totals = dict(gain=g/100, valid=len(valid), early=sum(x['terminated'] for x in arm),
                      kept=sum(x['maintained'] for x in arm),
                      missed_gap=sum(x['gap_m_s']<.15 for x in valid),
                      missed_mae=sum(x['mae_m_s']>.15 for x in valid),
                      joint=sum(x['joint'] for x in arm),
                      slow_first=len(passed[0]),fast_first=len(passed[1]),
                      both=len(passed[0]&passed[1]), lost_valid=len(baseline-now),
                      gained_valid=len(now-baseline))
        counts.append(totals)
        table.append('| {gain:g}× | {valid} | {kept} | {missed_gap} | {missed_mae} | **{joint}** | {slow_first} | {fast_first} | {both} |'.format(**totals))
        for name in ('All',*ORDERS):
            subset = [x for x in valid if name=='All' or x['order']==name]
            stat = dict(gain=g/100,order=name,walks=len(subset))
            for k in ('mae_m_s','gap_m_s','slow_overall_m_s','fast_overall_m_s',
                      'slow_first_m_s','fast_first_m_s','gap_first_m_s',
                      'slow_second_m_s','fast_second_m_s','gap_second_m_s'):
                stat[k] = average(subset,k)
            timing.append(stat)
            if name=='All':
                metrics = ' | '.join(fmt(stat[k]) for k in ('slow_overall_m_s','fast_overall_m_s',
                        'mae_m_s','gap_first_m_s','gap_second_m_s','gap_m_s'))
                split.append(f"| {g/100:g}× | {metrics} | {len(baseline-now)} | {len(now-baseline)} |")
    return table, split, timing, counts


def main():
    status = read(DEST/'results.json')
    check(status['status']=='done' and status['seed']==710002, 'Expected a completed seed 710002 probe')
    check(status['completed']==160 and status['checks'] and all(status['checks'].values()), 'Incomplete validation')
    check(status['model']==read(ARCHIVE/'summary.json')['checkpoint']['model'], 'Unexpected source policy')
    for g in GAINS:
        for key in (f'g{g}-a', f'g{g}-b'):
            for name in ('score','windows'):
                file = DEST / key / f'{name}.json'
                check(hashlib.sha256(file.read_bytes()).hexdigest()==status['panels'][key][name+'_sha256'], file)
    trials = extract()
    table, split, timing, counts = summarize(trials)
    top = max(row['joint'] for row in counts)
    tied = ' and '.join(f"{row['gain']:g}×" for row in counts if row['joint']==top)
    recommended=min((s for s in timing if s['order']=='All' and
                     any(r['gain']==s['gain'] and r['joint']==top for r in counts)),
                    key=lambda s:(s['mae_m_s'] if s['mae_m_s'] is not None else math.inf,s['gain']))
    selected=[x for x in trials if x['gain']==recommended['gain']]
    early=[x for x in selected if not x['walking']]
    check(len(early)==2 and all(x['start']==62010003 and x['terminated'] and x['seconds']==1.104 for x in early), 'Expected matched early terminations')
    check(all(x['terminated'] and x['seconds']==1.104 for x in trials if x['start']==62010003), 'Unexpected neutral block')
    text = [
        '# Walker2d | Rapid short steps and speed commands','',
        f'Highest joint count on this panel was **{top}/40** at **{tied}**. The 1× reference recorded {counts[0]["joint"]}/40. '
        'These paired replays use 20 previously examined starts. Confirmation requires fresh starts. The original Phase 5 decision remains unchanged.','',
        '## Paired outcomes','',
        '| Gain | Walks | Kept | Gap misses | MAE misses | Joint /40 | Slow first /20 | Fast first /20 | Both /20 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',*table,'',
        'Each gain uses both command orders at each start. Walks and kept repairs count trials out of 40. '
        'A joint pass requires valid gait, no rapid short steps, mean absolute error (MAE) ≤ 0.15 m/s and fast minus slow speed ≥ 0.15 m/s. '
        'Miss counts cover valid walks only and may overlap. The last column counts starts that passed in both orders.','',
        '## Speed response and gait changes','',
        '| Gain | Slow | Fast | MAE | Gap at 0–1 s | Gap at 1–2 s | Full gap | Walks lost | Walks gained |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',*split,'',
        'Speed means use valid walks at each gain, in m/s. Each gap compares the same part of the slow and fast command intervals. '
        'Walks lost and gained compare matching start and order pairs with 1×. An invalid walk cannot demonstrate a retained repair.','',
        '## Interpretation','',
        f"Among the gains tied for the highest joint count, {recommended['gain']:g}× had the lower mean absolute speed error ({recommended['mae_m_s']:.4f} m/s). This is an exploratory preference for a separate confirmation run. No gain was written back to the policy.",'',
        'At 1.25×, all 38 valid walks met both speed checks and retained the repair. The two incomplete trials came from the same start (62010003). This start terminated at 1.104 seconds at every gain, before the first speed change at 2 seconds. At 1.5×, one additional fast-first trial terminated early.','',
        '## Reproducibility','',
        'Rapid-Variant used training seed 710002 and the final checkpoint after 6 million additional steps. '
        'Only the normalized speed input changed, relative to the 1.30 m/s reference. '
        'Each replay used four two-second blocks. The first and last requested 1.30 m/s and the middle blocks requested 1.10 and 1.50 m/s in either order. '
        'Panel A reproduced the archived scores for every original 1× trial. Panel B reversed the order at each start. '
        'All 160 trials matched the archived initial state hashes. Decisions use unrounded values.','',
        '[Trial records](Trials.csv) · [Timing by order](Timing.csv) · [Counts](Counts.csv) · [Run record](results.json)','']
    export('Trials.csv',trials)
    export('Timing.csv',timing)
    export('Counts.csv',counts)
    (DEST/'Summary.md').write_text('\n'.join(text),encoding='utf8')
    print('\n'.join(table+split))


if __name__ == '__main__':
    main()
