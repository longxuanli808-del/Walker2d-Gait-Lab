"""Phase 4E.15. Read saved Walker2d evaluations without opening policy files."""
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from statistics import mean, median

import numpy as np

HERE = Path(__file__).resolve().parent
HIST = HERE.parent / 'p4e14/archive/results/p4e14'
NEW = HERE / 'archive/results/p4e15'
DEST = HERE.parents[2] / 'outputs/Train5080/Phase4E15'
sys.path[:0] = [str(HERE/'src'), str(HERE.parent/'p4e12/src')]
import stride
import heel

SEED = 37401
OLD, PLAN = 'Historical', 'Plan A'
DEV, HOLD, FRESH = 'Development', 'Held-out', 'Fresh'
BASE, END = 6_000_000, 10_000_000
LEVELS = (BASE, 6_499_200, 6_998_400, 7_497_600, 8_000_000, 8_499_200, 8_998_400, 9_497_600, END)
SHARED = (BASE, 8_000_000, END)
SETS = {DEV: (462000, ''), HOLD: (550000, '-hold'), FRESH: (560000, '-fresh')}
CHECKS = dict(pace='speed', upright='torso tilt', ground='unsupported time >20%',
              balanced='load balance', alternating='alternation', low_slip='slip',
              drag_ok='foot drag', period_ok='step timing', lead_ok='alternating lead',
              symmetry_ok='symmetry', clearance_ok='foot clearance')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def label(arm, steps, split):
    suffix = SETS[split][1]
    level = f'{steps//1_000_000}M' if arm == OLD else str(steps)
    return f's{SEED}-flight0-{level}{suffix}'


def startup(q):
    """Observe all starts with a full first second, including later failures."""
    if len(q) < 126:
        return None, None
    x, _ = stride._kinematics(np.asarray(q[:126], dtype='f8'))
    dx = x[:, 0] - x[:, 1]
    sustained = any(b-a >= 5 for sign in (1, -1) for a,b in stride._runs(sign*dx >= .10))
    return float(np.max(np.abs(dx)) * 100), sustained


def trials(folder, split, arm, steps):
    """Check labels and add secondary measures without changing the flight decision."""
    tag = label(arm, steps, split)
    path = Path(folder)/'diagnostics'/tag
    scores = json.loads(path.with_suffix('.scores.json').read_bytes())
    meta = json.loads(path.with_suffix('.json').read_bytes())
    trace = path.with_suffix('.npz')
    first = SETS[split][0]
    rows = sorted(scores['episodes'], key=lambda r:r['start'])
    original = sorted(meta['episodes'], key=lambda r:r['start'])
    require(scores['label'] == meta['label'] == tag and meta['group'] == 'flight0'
            and meta['train_seed'] == SEED and meta['steps'] == steps
            and [r['start'] for r in rows] == meta['starts'] == list(range(first, first+20))
            and len(original) == len({r['initial_hash'] for r in rows}) == 20,
            f'Wrong evaluation set {tag}')
    require(hashlib.sha256(trace.read_bytes()).hexdigest() == meta['sha256'], f'Trace mismatch {tag}')
    with np.load(trace, allow_pickle=False) as z:
        for r, initial in zip(rows,original):
            key = str(r['start'])
            where = f'{tag} start {key}'
            require(all(initial[k] == r[k] for k in ('start','steps','full','initial_hash','terminated','truncated')),
                    f'Metadata mismatch in {where}')
            n = r['steps']
            q, f = z['p'+key], z['f'+key]
            require(q.shape == (n+1,9) and f.shape == (4*n,5)
                    and np.isfinite(q).all() and np.isfinite(f).all(), f'Invalid trace in {where}')
            require(0 < n <= 1000 and math.isclose(r['seconds'], n*.008)
                    and r['full'] == (r['truncated'] and not r['terminated'])
                    and (n == 1000 if r['full'] else r['terminated']), f'Invalid duration in {where}')
            valid = r['full'] and r['eligible'] and all(r[k] for k in CHECKS)
            require(r['gait'] is valid, f'Invalid walking label in {where}')
            if r['full']:
                require(0 <= r['unloaded'] <= 1 and r['ground'] == (r['unloaded'] <= .20)
                        and math.isfinite(r['post_speed']), f'Invalid measurement in {where}')
            event = r['unloaded'] > .10 if valid else None
            require(r['symptom'] is event, f'Invalid flight event in {where}')
            r['strict_walk'] = bool(valid and not event)
            r['persistent_toe'] = None
            r['startup_max_cm'], r['startup_lead'] = startup(q)
            if not valid:
                continue
            require(r['excess_flight'] is event
                    and r['fast_short'] is (r['step_hz'] > 5 and r['placement_m'] < .30)
                    and r['hard_landing'] is (r['landing_bw'] > 4), f'Invalid event in {where}')
            try:
                y = heel.inspect(dict(r), q, f)
            except ValueError as exc:
                if str(exc) == 'Passing walk lacks three complete usable stances per foot':
                    continue
                raise
            r.update({k:y[k] for k in heel.FIELDS if k != 'symptom'})
            r['toe_1cm'] = y['no_lower_1cm'] >= .80
            r['toe_3cm'] = y['no_lower_3cm'] >= .80
    return rows


def count(rows, field):
    return sum(r[field] for r in rows) if rows else None


def average(rows, field):
    return mean(r[field] for r in rows) if rows else None


def baseline(walks, affected):
    return walks >= 16 and affected*10 >= walks*3


def summarize(split, arm, steps, rows):
    full = [r for r in rows if r['full']]
    early = [r['seconds'] for r in rows if not r['full']]
    good = [r for r in rows if r['gait']]
    toe = [r for r in good if r['persistent_toe'] is not None]
    starts = [r for r in rows if r['startup_max_cm'] is not None]
    stances = sum(r['stances_l']+r['stances_r'] for r in toe)
    misses = sum(r['missed_lower_l']+r['missed_lower_r'] for r in toe)
    w, h = len(good), count(good, 'symptom')
    return dict(split=split, arm=arm, training_seed=SEED, total_steps=steps, starts=len(rows),
                full_8s=len(full), early=len(early), completed_but_failed=len(full)-w,
                unassessable=len(rows)-w, median_early_s=median(early) if early else None,
                walking=w, strict_walks=sum(r['strict_walk'] for r in rows),
                excess_flight=h, event_fraction=h/w if w else None,
                r0_eligible=baseline(w,h), primary_endpoint=split==HOLD and arm==PLAN and steps==END,
                mean_unsupported_fraction=average(good,'unloaded'), mean_speed_m_s=average(good,'post_speed'),
                startup_n=len(starts), startup_lead=count(starts,'startup_lead'),
                median_startup_max_cm=median(r['startup_max_cm'] for r in starts) if starts else None,
                toe_scored=len(toe), persistent_toe=count(toe,'persistent_toe'),
                toe_1cm=count(toe,'toe_1cm'), toe_3cm=count(toe,'toe_3cm'),
                stances=stances, lowered_stances=stances-misses if stances else None,
                rapid_short=count(good,'fast_short'), hard_landing=count(good,'hard_landing'),
                ineligible=sum(not r['eligible'] for r in full),
                **{'failed_'+k:sum(not r[k] for r in full) for k in CHECKS})


def compare(split, steps, a, b):
    require(len(a) == len(b) == 20 and all((x['start'],x['initial_hash'])==(y['start'],y['initial_hash'])
            for x,y in zip(a,b)), 'Mismatch in paired initial states')
    both = [(x,y) for x,y in zip(a,b) if x['gait'] and y['gait']]
    pairs = [(x,y) for x,y in both if abs(x['post_speed']-y['post_speed']) <= .20]
    matched = [x['start'] for x,y in pairs]
    n = len(matched)
    return dict(split=split, total_steps=steps, training_seed=SEED, starts=20,
                historical_walks=count(a,'gait'), plan_a_walks=count(b,'gait'),
                gained=sum(not x['gait'] and y['gait'] for x,y in zip(a,b)),
                lost=sum(x['gait'] and not y['gait'] for x,y in zip(a,b)), both_walk=len(both),
                speed_matched=n, historical_events=sum(x['symptom'] for x,y in pairs) if n else None,
                plan_a_events=sum(y['symptom'] for x,y in pairs) if n else None,
                mean_flight_diff_pp=100*mean(y['unloaded']-x['unloaded'] for x,y in pairs) if n else None,
                matched_starts=' '.join(map(str,matched)))


def detail(split, arm, steps, row, comparison):
    matched = comparison['matched_starts'].split() if comparison else None
    out = dict(split=split, arm=arm, training_seed=SEED, total_steps=steps,
               start=row['start'],initial_hash=row['initial_hash'],seconds=row['seconds'],
               full_8s=row['full'],walking=row['gait'],strict_walk=row['strict_walk'],
               speed_matched=str(row['start']) in matched if comparison else None,
               startup_max_cm=row['startup_max_cm'],startup_lead=row['startup_lead'])
    out.update({name:row[name] if row['full'] else None for name in ('eligible',*CHECKS)})
    out.update({name:row.get(name) if row['gait'] else None for name in
                ('post_speed','unloaded','excess_flight','step_hz','placement_m','fast_short',
                 'landing_bw','hard_landing','persistent_toe','toe_1cm','toe_3cm','heel_cm',
                 'pitch_deg','no_lower_l','no_lower_r','stances_l','stances_r',
                 'missed_lower_l','missed_lower_r')})
    return out


def fmt(x, spec='.2f'):
    return format(x, spec) if x is not None else '—'


def rate(hits, n):
    return f'{hits}/{n}' if n else '—'


def explain(s):
    if s['r0_eligible']:
        return 'Both thresholds were met. The reward remains eligible as an exploratory R0 candidate.'
    if s['walking'] < 16:
        return 'Fewer than 16 trials qualified as walks. This R0 checkpoint fails the walking prerequisite.'
    return ('Walking met the minimum, but excess flight affected fewer than 30% of valid walks. '
            'The target fault was too infrequent to qualify this R0 checkpoint.')


def render(summaries, comparisons):
    p = next(s for s in summaries if s['primary_endpoint'])
    fresh = next(s for s in summaries if s['split']==FRESH)
    paired = next(c for c in comparisons if c['split']==HOLD)
    w, h = p['walking'], p['excess_flight']
    verdict = 'qualified' if p['r0_eligible'] else 'did not qualify'
    event = (f'Excess flight affected {h}/{w} valid walks ({h/w:.1%}).' if w
             else 'No walk qualified for flight scoring.')
    fresh_event = (f"Excess flight affected {fresh['excess_flight']}/{fresh['walking']} of these walks."
                   if fresh['walking'] else 'No fresh walk qualified for flight scoring.')
    lines = [
        '# Walker2d | R0 after a lower learning rate', '',
        'Phase 4E.15 · Plan A · Exploratory follow-up · One training seed (37401)', '',
        '## Primary result at 10 million steps', '',
        f'**R0 {verdict} on the original 20 evaluation starts.** '
        f"Plan A produced {w}/20 walks, including {p['strict_walks']}/20 strict walks. {event} {explain(p)}", '',
        f"On the same 20 starts, the historical policy passed {paired['historical_walks']}/20. "
        f"Plan A gained {paired['gained']} and lost {paired['lost']} walking passes. "
        f"The fresh starts produced {fresh['walking']}/20 walks. {fresh_event} "
        'This secondary check does not change the primary decision.', '',
        'The R0 screen requires at least 16/20 walks and excess flight in at least 30% of valid walks. '
        'The screen asks whether a walking baseline still exhibits the target fault. '
        'A repair comparison requires a separate R1 policy.', '',
        '![Walking and excess flight at each checkpoint](Phase4E15-Figure.png)', '',
        '## Walking and flight', '',
        'The two rows at six million steps represent the same checkpoint. Subsequent checkpoints align '
        'with complete PPO updates at roughly 500,000-step intervals. The table gives exact step counts. '
        'Only Plan A on the original held-out starts at 10 million steps determines the primary result.', '',
        '| Starts | Steps | R0 | Full 8 s | Walks | Strict | Excess / walks | Mean unsupported | Speed (m/s) |',
        '|---|---:|---|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        lines.append(f"| {s['split']} | {s['total_steps']:,} | {s['arm']} | {s['full_8s']}/20 "
                     f"| {s['walking']}/20 | {s['strict_walks']}/20 | {rate(s['excess_flight'],s['walking'])} "
                     f"| {fmt(s['mean_unsupported_fraction'],'.2%')} | {fmt(s['mean_speed_m_s'],'.3f')} |")
    lines += ['', 'A walk must complete eight seconds, satisfy eligibility and pass all eleven gait checks. '
              'The flight screen permits at most 20% unsupported time. More than 10% unsupported time '
              'over the final seven seconds counts as excess flight. A strict walk stays at or below 10%. '
              'Support requires a load of at least 5% of body weight on one foot for at least 8 ms. '
              'Event counts, speed and average unsupported time use valid walks only. A dash indicates '
              'an unavailable measure.', '',
              '## Same starts, comparable speeds', '',
              'The paired results below are descriptive. Gains and losses use all 20 common starts. '
              'The event comparison requires a walk under both schedules and speeds within 0.20 m/s. '
              'The last column gives the paired mean change in unsupported time in percentage points, '
              'calculated as Plan A minus historical.', '',
              '| Starts | Steps | Gained | Lost | Both walk | Matched | Historical events | Plan A events | Change (pp) |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for c in comparisons:
        n = c['speed_matched']
        lines.append(f"| {c['split']} | {c['total_steps']:,} | {c['gained']} | {c['lost']} | "
                     f"{c['both_walk']} | {n} | {rate(c['historical_events'],n)} | "
                     f"{rate(c['plan_a_events'],n)} | {fmt(c['mean_flight_diff_pp'],'+.2f')} |")
    lines += ['', '## Starting motion and secondary gait observations', '',
              'For every trial lasting at least one second, we measured the largest horizontal separation '
              'between foot centers from 0 to 1 s inclusive and report the median in centimeters. '
              'An early lead requires either foot to lead by at least 10 cm for five consecutive pose '
              'samples at 125 Hz during this interval. Starting motion includes later failed walks.', '',
              'The toe measure requires at least three complete measurable stances per foot. Persistent '
              'toe posture means that for at least one foot, the heel failed to lower to within 2 cm of the '
              'floor for two consecutive loaded samples in at least 80% of its stances. This measures '
              'geometry under load. Rapid short steps require more than five steps per second and median '
              'placement below 30 cm. A hard landing requires the touchdown load statistic to exceed '
              'four times body weight. These observations do not change the screen.', '',
              '| Starts | R0 | Steps | First second (cm) | Early lead | Persistent toe | Heel lowered / stances | Rapid steps | Hard landings |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        n = s['walking']
        lines.append(f"| {s['split']} | {s['arm']} | {s['total_steps']:,} | {fmt(s['median_startup_max_cm'])} "
                     f"| {rate(s['startup_lead'],s['startup_n'])} | {rate(s['persistent_toe'],s['toe_scored'])} "
                     f"| {rate(s['lowered_stances'],s['stances'])} | {rate(s['rapid_short'],n)} "
                     f"| {rate(s['hard_landing'],n)} |")
    lines += ['', '## Why walks failed', '',
              'All 20 trials count toward the walking rate. A completed trial may fail several checks. '
              'Failed walks receive no flight, toe, step or impact label.', '',
              '| Starts | R0 | Steps | Early exits | Median early duration (s) | Failed after 8 s | Failed checks on completed trials |',
              '|---|---|---:|---:|---:|---:|---|']
    for s in summaries:
        fails = [f"{name} ({s['failed_'+k]})" for k,name in CHECKS.items() if s['failed_'+k]]
        if s['ineligible']:
            fails.insert(0, f"eligibility ({s['ineligible']})")
        lines.append(f"| {s['split']} | {s['arm']} | {s['total_steps']:,} | {s['early']} "
                     f"| {fmt(s['median_early_s'],'.3f')} | {s['completed_but_failed']} "
                     f"| {', '.join(fails) or ('None' if s['full_8s'] else '—')} |")
    lines += ['', '## Design and limitations', '',
              'Both runs used the original R0 reward. The historical run used a learning rate of 0.0003 '
              'and continued through the 6M checkpoint. Plan A restored that checkpoint with its optimizer '
              'and normalization statistics, restarted episodes and random streams, and used 0.0001 for '
              'the final 4M steps. Differences may '
              'reflect both the restart and the learning rate. This comparison cannot isolate their effects.', '',
              'The historical outcomes were known before Plan A. The development starts are 462000–462019, '
              'the original held-out starts are 550000–550019 and the fresh starts are 560000–560019. '
              'The 300 evaluation rows include repeated observations of 60 starting states. Replication '
              'with independent training seeds is still pending.', '',
              '[Summary](Phase4E15-Summary.csv) · [Matched starts](Phase4E15-Pairs.csv) · '
              '[Trial data](Phase4E15-Trials.csv)', '']
    return '\n'.join(lines)


def figure(summaries, dest):
    """Render a compact, reproducible PNG using the same sorted rows as the tables."""
    with tempfile.TemporaryDirectory() as temp:
        backups = {k:os.environ.get(k) for k in ('MPLCONFIGDIR','XDG_CACHE_HOME')}
        try:
            os.environ.update(dict.fromkeys(backups, temp))
            import matplotlib
            matplotlib.use('Agg')
            from matplotlib import pyplot as plt
            from matplotlib.patches import Rectangle
        finally:
            for key, value in backups.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        ink, grey, line = '#122d50', '#455d74', '#dbe4ee'
        green, rust, cloud = '#137e77', '#c44919', '#dce6f1'
        fig = plt.figure(figsize=(12,8), facecolor='white')
        def txt(x,y,s,size=11,c=ink,bold=False,right=False):
            return fig.text(x,y,s,ha='right' if right else 'left',va='center',fontsize=size,
                            color=c,weight='bold' if bold else 'normal',fontfamily='DejaVu Sans')
        def box(x,y,w,h,c):
            fig.add_artist(Rectangle((x,y),w,h,transform=fig.transFigure,facecolor=c,
                                     linewidth=0,zorder=-1))
        txt(.055,.953,'WALKER2D     /     PHASE 4E.15     /     R0',10,grey,True)
        txt(.945,.953,'PPO     /     SEED 37401',10,grey,True,True)
        txt(.055,.894,'Walking after the 6M checkpoint',22,ink,True)
        txt(.055,.846,'Plan A resumed R0 at a learning rate of 0.0001. The historical run continued at 0.0003.',11,grey)
        box(.055,.811,.890,.0015,line)
        txt(.055,.773,'Plan A on 20 development starts',12,ink,True)
        for x,c,name in zip([.441,.584,.752],[green,rust,cloud],['Strict walk','Excess flight','Failed walking check']):
            box(x,.765,.012,.016,c)
            txt(x+.018,.773,name,10,grey)
        dev = [s for s in summaries if s['split']==DEV and s['arm']==PLAN]
        ax = fig.add_axes([.099,.472,.83,.247])
        ax.set_xlim(-.55,8.55)
        ax.set_ylim(0,20.15)
        ax.set_yticks([0,5,10,15,20])
        ax.set_ylabel('Trials',color=grey,labelpad=8)
        ax.tick_params(length=0,pad=6,labelcolor=grey)
        ax.set_xticks(range(9),[f"{s['total_steps']/1e6:.1f}M" for s in dev],weight='bold')
        ax.set_axisbelow(True)
        ax.grid(axis='y',color=line)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for j,s in enumerate(dev):
            bottom = 0
            for n,c in zip([s['strict_walks'],s['excess_flight'] or 0,s['unassessable']],
                           [green,rust,cloud]):
                if n:
                    ax.bar(j,n,width=.64,bottom=bottom,color=c)
                    if n<2:
                        ax.text(j+.36,bottom+n/2,str(n),color=grey,va='center',fontsize=8)
                    else:
                        ax.text(j,bottom+n/2,str(n),color=ink if c==cloud else 'white',
                                ha='center',va='center',fontsize=10,weight='bold')
                bottom += n
            require(bottom==20,'Invalid event fractions in figure')
        txt(.055,.398,'Training steps are rounded. The 6M bar shows the shared checkpoint before the learning rate changed.',9.5,grey)
        box(.055,.368,.89,.0015,line)
        txt(.055,.332,'Evaluation at 10 million steps',13,ink,True)
        primary = next(s for s in summaries if s['primary_endpoint'])
        passed = primary['r0_eligible']
        txt(.945,.332,'R0 screen met' if passed else 'R0 screen missed',11,
            green if passed else rust,True,True)
        box(.055,.270,.89,.038,'#f0f4f9')
        xvals = [.070,.36,.471,.59,.712,.833,.927]
        def table_row(y,fields,header=False,bold=False):
            for i,(x,s) in enumerate(zip(xvals,fields)):
                txt(x,y,s,9.5 if header else 10.5,grey if header else ink,
                    header or bold,i>0)
        table_row(.289,['Policy and starts','Walks','Strict','Excess','Mean flight','Toe posture','Rapid'],True)
        rows = [s for s in summaries if s['split']!=DEV]
        for i,s in enumerate(rows):
            y=.245-i*.044
            label = 'fresh' if s['split']==FRESH else 'original'
            n=s['walking']
            table_row(y,[s['arm']+' · '+label,f'{n}/20',f"{s['strict_walks']}/20",
                         rate(s['excess_flight'],n),fmt(s['mean_unsupported_fraction'],'.2%'),
                         rate(s['persistent_toe'],s['toe_scored']),rate(s['rapid_short'],n)],
                      bold=s['primary_endpoint'])
            box(.055,y-.022,.89,.0015,line)
        txt(.055,.093,'The primary R0 screen requires 16/20 walks and excess flight in at least 30% of walks on the original starts.',10,ink,True)
        txt(.055,.052,'Strict walks allow up to 10% unsupported time. Excess flight is above 10% and at most 20% in qualifying walks.',9.5,grey)
        fig.savefig(dest/'Phase4E15-Figure.png',dpi=175,metadata={'Title':'Plan A · Walker2d R0'})
        plt.close(fig)


def build(historical=HIST, plan=NEW, dest_path=DEST, draw=True):
    heel.selftest()
    summaries, comparisons, details, seen = [], [], [], {}
    for split,levels in [(HOLD,(END,)),(FRESH,(END,)),(DEV,LEVELS)]:
        for steps in levels:
            groups = {}
            if split!=FRESH and steps in SHARED:
                groups[OLD] = trials(historical,split,OLD,steps)
            groups[PLAN] = trials(plan,split,PLAN,steps)
            comparison = None
            if OLD in groups:
                comparison = compare(split,steps,groups[OLD],groups[PLAN])
                comparisons.append(comparison)
                if steps == BASE:
                    require(groups[OLD]==groups[PLAN], '6M replay differs from the historical starting point')
            for arm,rows in groups.items():
                for row in rows:
                    require(seen.setdefault(row['start'],row['initial_hash'])==row['initial_hash'],
                            'Initial state changed across checkpoints')
                summaries.append(summarize(split,arm,steps,rows))
                details.extend(detail(split,arm,steps,row,comparison) for row in rows)
    require(len(seen)==len(set(seen.values()))==60 and len(details)==300 and len(summaries)==15
            and len(comparisons)==4, 'Unexpected number of trials, starts or checkpoints')
    result = render(summaries,comparisons)
    dest = Path(dest_path)
    dest.mkdir(parents=True,exist_ok=True)
    if draw:
        figure(summaries,dest)
    for name,data in [('Summary',summaries),('Pairs',comparisons),('Trials',details)]:
        with (dest/f'Phase4E15-{name}.csv').open('w',encoding='utf-8',newline='') as f:
            out = csv.DictWriter(f,fieldnames=list(data[0]))
            out.writeheader()
            out.writerows(data)
    path = dest/'Phase4E15-Report.md'
    path.write_text(result,encoding='utf-8')
    return path


if __name__=='__main__':
    print(build())
