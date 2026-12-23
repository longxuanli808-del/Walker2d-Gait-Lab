"""Paired command-order diagnostics on the two frozen Rapid checkpoints."""
from collections import Counter
from statistics import mean
from report import (OUT, ARCHIVE, ORDERS, by_order, endpoint, matched, num, panel, paired_table,
                    passes, reasons, save, speed_table)

DEST = OUT.parent / 'Phase6-Rapid-D-Order'


def combined(label, folder, swap_folder):
    orig, _, check, _, _ = endpoint(folder/label)
    rev, _, _ = panel(swap_folder, label, 'Swapped')
    reverse = {r['start']:r for r in rev}
    assert reverse.keys() == set(check['starts'])
    rows = []
    for x in orig:
        y = reverse[x['start']]
        assert y['initial_hash'] == x['initial_hash'] and y['order'] != x['order']
        for r in (x,y):
            r['change_after_swap'] = {(True,True):'Both pass',(True,False):'Lost pass',
                (False,True):'Gained pass',(False,False):'Neither passes'}[x['joint_pass'],y['joint_pass']]
            rows.append(r)
    return rows


def order_notes(label, rows):
    first, second = [by_order(rows,order) for order in ORDERS]
    assert [r['start'] for r in first] == [r['start'] for r in second]
    counts = Counter((a['joint_pass'],b['joint_pass']) for a,b in zip(first,second))
    return (f"- {label} · {counts[True,True]} passed both orders, {counts[True,False]} only slow first, "
            f"{counts[False,True]} only fast first, {counts[False,False]} neither.")


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    c = combined('Rapid-C', ARCHIVE, ARCHIVE.parent/'Phase6-Rapid-C-Order')
    d = combined('Rapid-D', OUT, DEST)
    valid = [(x,y) for x,y in matched(c,d) if x['order']=='fast first' and x['valid_walk'] and y['valid_walk']]
    if valid:
        def change(key):
            return mean(y[key]-x[key] for x,y in valid)
        slower = sum(y['slow_first_s_m_s'] < x['slow_first_s_m_s'] for x,y in valid)
        delta = (f"Across {len(valid)} matched valid fast-first walks, D changed mean speed in the first second "
                 f"after the switch by {change('slow_first_s_m_s'):+.4f} m/s relative to C. D was slower in "
                 f"{slower}/{len(valid)}. The mean change in absolute error during that second was "
                 f"{change('slow_first_s_mae_m_s'):+.4f} m/s. The mean speed gap changed by {change('gap_m_s'):+.4f} m/s.")
    else:
        delta = 'There were no matched valid fast-first walks.'
    order_groups = [(f'{label} · {order}', by_order(rows,order))
                    for order in ORDERS for label,rows in [('C',c),('D',d)]]
    panel_groups = [(f'{label} · {name}', [r for r in rows if r['panel']==name])
                    for label,rows in [('C',c),('D',d)] for name in ('Original','Swapped')]
    lines = [
        '# Phase 6 · Rapid short steps · Command-order check', '',
        f"**D passed {passes(by_order(d,'slow first'))}/20 slow-first and {passes(by_order(d,'fast first'))}/20 fast-first trials.** "
        f"C passed {passes(by_order(c,'slow first'))}/20 and {passes(by_order(c,'fast first'))}/20 respectively.",
        '',
        delta, '', '## Results by command order', '', *speed_table(order_groups), '',
        'Each 8 s trial began and ended at 1.30 m/s. The middle two blocks targeted 1.10 and 1.50 m/s in opposite orders. '
        'Speed columns use m/s and valid walks. The slow columns split the two-second slow block. Flight and toe flags are descriptive.', '',
        *[f'- {name} missed trials · {reasons(rows)}.' for name,rows in order_groups],
        '', '## Paired changes', '',
        'Pass counts include all starts. Signed differences use D minus C for matching starts where both walked.', '',
        *paired_table(c,d), '', order_notes('C', c), order_notes('D', d),
        '', '## The same trials grouped by evaluation panel', '', *speed_table(panel_groups), '',
        'The original 20 trials determine the primary decision. The 20 reversed trials diagnose order sensitivity. '
        'Each policy saw every initial state in both orders. Initial hashes and reset IDs matched across policies and orders. '
        'A pass requires valid gait, no rapid short steps, MAE ≤ 0.15 m/s and speed gap ≥ 0.15 m/s.', '',
        'The same 20 development starts appear throughout. The order changes both the preceding command and the timing of the slow block. '
        'These data cannot isolate those two effects or estimate variation across training seeds.', '',
        '[Paired trials](Trials.csv) · [Primary assessment](../Phase6-Rapid-D/Results.md)']
    save(DEST, c+d, lines)


if __name__=='__main__':
    main()
