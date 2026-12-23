"""Predeclared 4E.20 development screens. All denominators include failed walks."""
from statistics import mean
from compare19 import score_panel,compare

def endpoint(stage,seed,score,controls):
    if stage=='T0':
        checked=score_panel('Toe',score,range(1840000,1840020),True)
        w,n=checked['walking'],checked['symptom_n']
        eligible=w>=16 and not checked['unscored'] and n*10>=3*w
        assert checked['eligible']==eligible
        label='eligible' if eligible else ('gait failed' if w<16 else 'missing' if checked['unscored'] else 'no baseline')
        return dict(result=f'{w}/20 walk | {n}/{w} toe | {label}' if w else '0/20 walk | toe unassessable',
                    eligible=eligible,status=label,walking=w,affected=n if w else None,timeline=score['timeline'])
    assert stage=='F1'
    b=score_panel('Flight',score,fresh=True)
    base=controls[str(seed)]
    ref,a=base['F0'],base['F1']
    x=compare('Flight',ref,a)
    y=compare('Flight',ref,b)
    # Estimate the direct fixed vs ramp effect only where both are assessable.
    direct=compare('Flight',a,b)
    common=sorted(set(x['matched_starts']) & set(y['matched_starts']) & set(direct['matched_starts']))
    effect={}
    for name,fit in (('reference',ref),('fixed',a),('ramp',b)):
        subset=[r for r in fit['rows'] if r['start'] in common]
        effect[name]=mean(r['unloaded'] for r in subset) if common else None
    return dict(status=y['status'],fixed=x,ramp=y,three_way_starts=common,three_way_fraction=effect,
                result=f"A {a['walking']}/20 B {b['walking']}/20 | {y['target_text']} | {y['status']}")
