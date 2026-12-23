"""Paired command-order diagnostic on the frozen Rapid-C checkpoint."""
import csv
from collections import Counter
from hashlib import sha256
from statistics import mean
from report import OUT, average, load, num, trial

DEST = OUT.parent / 'Phase6-Rapid-C-Order'


def panel(folder, name):
    score, check, w = [load(folder / (f+'.json')) for f in ('score','verified','windows')]
    assert sha256((folder/'score.json').read_bytes()).hexdigest() == check['score_hash']
    assert score['trace_sha256'] == check['trace_sha256']
    assert score['track'] == 'Rapid' and score['commands']
    rows = {}
    for i,r in enumerate(score['rows']):
        k = r['start']
        assert k == score['starts'][i] == check['starts'][i] and k not in rows
        assert r['order'] == i%2 and r['initial_hash'] == check['initial_hashes'][i]
        t = trial('Rapid-C',r,w)
        slow = w[str(k)]['slow'] if r['full'] else []
        t.update(panel=name, slow_first_s_m_s=mean(slow[:5]) if slow else None,
                 slow_second_s_m_s=mean(slow[5:]) if slow else None)
        rows[k] = t
    assert len(rows) == len(set(check['initial_hashes'])) == 20
    assert sum(t['joint_pass'] for t in rows.values()) == check['joint']
    assert sum(t['valid_walk'] for t in rows.values()) == check['walking']
    assert sum(t['rapid_short_steps'] is True for t in rows.values()) == check['symptom_n']
    return rows


def passes(rows):
    return sum(t['joint_pass'] for t in rows)


def flags(rows, key):
    measured = [t[key] for t in rows if t[key] is not None]
    return f'{sum(measured)}/{len(measured)}'


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    orig, rev = panel(OUT/'Rapid-C','Original'), panel(DEST,'Swapped')
    assert orig.keys() == rev.keys()
    pairs = [(orig[k], rev[k]) for k in sorted(orig)]
    assert all(a['initial_hash']==b['initial_hash'] and a['order']!=b['order'] for a,b in pairs)
    flat = [t for pair in pairs for t in pair]
    slow, fast = [[t for t in flat if t['order']==order] for order in ('slow first','fast first')]
    assert [r['start'] for r in slow] == [r['start'] for r in fast]
    order_counts = Counter((a['joint_pass'],b['joint_pass']) for a,b in zip(slow, fast))
    transitions = Counter((a['joint_pass'],b['joint_pass']) for a,b in pairs)
    for a,b in pairs:
        for row in (a,b):
            row['change_after_swap'] = {(True,True):'Both pass',(True,False):'Lost pass',
                (False,True):'Gained pass',(False,False):'Neither passes'}[a['joint_pass'],b['joint_pass']]
    lines = [
        '# Phase 6 · Rapid-C command order',
        '',
        f"**Slow then fast passed {passes(slow)}/20. Fast then slow passed {passes(fast)}/20.** Both orders used the same 20 initial states, matched by reset ID and state hash.",
        '',
        f"The original panel passed {passes(orig.values())}/20 and the swapped panel passed {passes(rev.values())}/20. Swapping gained {transitions[False,True]} passes and lost {transitions[True,False]}.",
        '',
        f"Across matched starts, {order_counts[True,True]} passed both orders, {order_counts[True,False]} passed only slow first, {order_counts[False,True]} passed only fast first, and {order_counts[False,False]} passed neither.",
        '',
        '| Panel | Pass | Walk | Rapid | Slow | Fast | Gap | MAE | Slow 1st s | Slow 2nd s | Flight | Toe |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    notes = []
    for label, rows in [('Original', list(orig.values())),('Swapped',list(rev.values())),
                        ('Slow first',slow),('Fast first',fast)]:
        valid = [t for t in rows if t['valid_walk']]
        speed = ' | '.join(num(average(valid,k+'_m_s')) for k in
                            ['slow','fast','gap','mae','slow_first_s','slow_second_s'])
        lines.append(f"| {label} | {passes(rows)}/20 | {len(valid)}/20 | {flags(valid,'rapid_short_steps')} | {speed} | {flags(valid,'secondary_flight')} | {flags(valid,'secondary_toe')} |")
        missed = Counter(r['outcome'] for r in rows if not r['joint_pass'])
        notes.append(f"- {label} missed trials · "+(', '.join(f'{v} {k}' for k,v in missed.items()) or 'none')+'.')
    lines += ['', 'The first two rows group by evaluation run. The last two regroup the same 40 trials by command order. Means use valid walks and m/s. The last two slow-speed columns split the two-second slow block. Flight and toe flags are descriptive.', '', *notes,'',
              'Each 8 s trial begins and ends at 1.30 m/s. The two middle blocks target 1.10 and 1.50 m/s in opposite orders. A pass requires a valid walk, no rapid short steps, MAE ≤ 0.15 m/s and speed gap ≥ 0.15 m/s.',
              '', 'This diagnostic reuses the frozen 12M-step C policy and development starts. Order changes both the preceding speed and the timing of each command. These paired results alone cannot isolate the mechanism or measure training-seed variability.',
              '', '[Paired trials](Trials.csv) · [Original assessment](../Phase6-Rapid-C/Results.md)']
    with (DEST/'Trials.csv').open('w',newline='',encoding='utf8') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    text='\n'.join(lines)+'\n'
    (DEST/'Results.md').write_text(text,encoding='utf8')
    print(text)


if __name__=='__main__':
    main()
