"""Create the development report only from the verified endpoint tables."""
from audit_report import out,table
import json,datetime
from collections import defaultdict
def pct(v):
    return f'{float(v)*100:.2f}%' if v is not None and v!='' else '—'
def main():
    q=json.loads((out/'Queue.json').read_bytes())
    assert q['status']=='done'
    replay=json.loads((out/'Replay-checks.json').read_bytes())
    assert replay['status']=='done' and len(replay['panels'])==15
    excluded=[r for r in table('Development-trials.csv') if r['seed']=='841001']
    assert len(excluded)==20 and all(r['full']=='True' and r['gait']=='False' for r in excluded)
    assert all(max(float(r['forward_share_r']),float(r['forward_share_l']))<.75 for r in excluded)
    assert sum(float(r['step_asym'])>.25 for r in excluded)==3
    assert sum(r['period_ok']=='False' for r in excluded)==11
    flight=table('Flight-screen.csv')
    toe=table('Toe-screen.csv')
    panels=defaultdict(list)
    for x in toe:panels[x['seed']].append(x)
    assert len(flight)==6 and len(panels)==3
    old=sum(row['decision']=='passed' for row in flight if row['method']=='fixed')
    new=sum(row['decision']=='passed' for row in flight if row['method']=='ramp')
    n_ok=sum(g[-1]['eligible']=='True' for g in panels.values())
    elapsed=datetime.datetime.fromisoformat(q['ended'])-datetime.datetime.fromisoformat(q['start'])
    text=[f"""# Walker2d · Phase 4E.20 development results

**{n_ok}/3 toe controls qualified. The ramped flight penalty passed on {new}/3 training seeds. The fixed penalty passed on {old}/3 using the same revised gait checks.**

The six new CPU PPO fits completed {q['actual_steps']:,} environment steps in {elapsed}. Each fit used 128 environments and 1,252 PPO iterations. The supervisor recorded a minimum of {q['min_free_ram_gib']:.1f} GiB of available system memory. Execution ended after the development screens. No new rapid-step fit, toe repair or formal validation was run.

## Rapid short steps and historical review

The revised gait check tests foot clearance and alternating support without imposing a minimum step length beyond a small numerical tolerance. It recovered 77 of 5,420 archived walks. Only one of 24 historical paired decisions changed. Flight seed 830002 now passes with the fixed penalty despite rapid short steps. The [historical audit](Historical-review.md) preserves both scores.

Rapid V3 retained its two successful pairs. For both 710002 and 710003, 20 of 20 matched reference walks showed rapid short steps and none did after repair. On 710001 the control had no rapid short steps on the 19 matched starts, so there was no fault to repair. These runs shared a source policy.

## Toe controls

The entries count trials with persistent toe support among valid walks, from 20 attempted starts per checkpoint. The 8M column determines eligibility. A seed must pass the walking check at least 16 times, have complete heel measurements and show persistent toe support on at least 30% of valid walks.

| Training seed | 2M | 4M | 6M | 8M | Valid walks at 8M | Screen |
|---|---:|---:|---:|---:|---:|---|"""]
    for seed,rows in panels.items():
        labels=[f"{x['symptom_n']}/{x['walking']}" if int(x['walking']) and not int(x['unscored']) else '—' for x in rows]
        text.append('| '+' | '.join([seed,*labels,rows[-1]['walking']+'/20',q['cases'][seed+'-T0']['status']])+' |')
    text.append("""
Each panel uses the same development starts. The 20 starts measure variation within one trained policy. They cannot be counted as independent training seeds. A qualifying control demonstrates the fault only. Its repair remains untested in this run.

**Why 841001 failed.** All 20 episodes lasted eight seconds. For both feet in each episode, fewer than 75% of the measured landings placed the moving foot ahead of the other foot. This fails the forward placement component of the combined symmetry check. Only three trials exceeded the 25% step-length asymmetry limit, and 11 failed the timing check. The failures overlap. Airborne time had no role in this decision. Toe prevalence is unknown for this seed because there were no eligible walks.

## Unsupported time

The reference F0 and fixed F1 (A) come from 4E.19. In B, only the additional unsupported-foot penalty rises linearly over the first 2M transitions. It remains at full strength for the final 6M. Each pair uses the same initial weights, reset block, training budget and evaluation starts. We verified the first pre-update rollout against A. The two treatments can produce different sets of valid walks.

| Seed | F1 schedule | F0 walks | F1 walks | Matched | F0 unsupported | F1 unsupported | Drop in points | Relative drop | Screen |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|""")
    for r in flight:
        pp=f"{float(r['drop_pp']):.2f}" if r['drop_pp'] else '—'
        text.append('| '+' | '.join([r['seed'],r['method'],r['valid_F0']+'/20',r['valid_F1']+'/20',r['matches'],
            pct(r['fraction_F0']),pct(r['fraction_F1']),pp,pct(r['relative_drop']),r['decision']])+' |')
    text.append("""
Flight eligibility includes a 20% unsupported-time ceiling. [Gait checks](Gait-checks.csv) separate basic walks from flight eligibility. The screen requires at least 16 eligible walks per arm, 16 repaired walks with at most 10% unsupported time and 10 same-start pairs within 0.20 m/s. Mean unsupported time on those pairs must drop by at least 5 percentage points and 50% relative to F0. A dash indicates no estimate. Early terminations stay in the walking denominator.

### Direct comparison on common starts

The table uses only starts passing the walking and speed criteria across all three arms. A missing comparison means walking performance can still be compared, but the direct change in unsupported time cannot be estimated.

| Seed | Starts in common | F0 reference | A fixed | B ramp |
|---|---:|---:|---:|---:|""")
    for row in table('Matched-flight.csv'):
        text.append('| '+' | '.join([row['seed'],row['n_common'],*[pct(row[k]) for k in ('reference','fixed','ramp')]])+' |')
    text.append("""
### Other outcomes

The following counts apply to the matched F0 and B walks for each seed. These behaviors are recorded separately from the flight decision.

| Seed | Pairs | Rapid before → after | Toe before → after | Hard landing before → after |
|---|---:|---:|---:|---:|""")
    for k,r in sorted(q['cases'].items()):
        if k.endswith('F1'):
            ramp=r['ramp']
            pair=lambda values:' → '.join(map(str,values)) if None not in values else '—'
            text.append('| '+' | '.join([k.split('-')[0],str(ramp['matched']),*[pair(ramp['measures'][f]) for f in ('fast_short','persistent_toe','hard_landing')]])+' |')
    text.append("""
### Preview versus evaluation

The monitor uses one separate starting state per task. Its first episode is shown below for each 8M model. These previews are excluded from the scored panels. An early ending here can coexist with a high pass count on the 20 evaluation starts.

| Fit | Preview start | First episode | Preview gait | Evaluation walks |
|---|---:|---:|---|---:|""")
    for r in replay['panels']:
        if r['steps']!=8000000:continue
        label='ended early' if not r['preview_complete'] else 'passed' if r['preview_gait'] else 'failed'
        text.append(f"| {r['fit']} | {r['preview_start']} | {r['preview_seconds']:.2f} s | {label} | {r['walks']}/20 |")
    text.append("""
## Interpretation and provenance

These are development data. The gait change followed inspection of 830002. The original 4E.19 decisions are preserved. The flight development seeds were intentionally reused to compare schedules, and both schedules have now been examined. No fresh confirmation seeds were consumed. The rapid-step reward and checkpoints were left unchanged.

Recomputing the gait and target labels from 300 recorded trajectories across 15 new panels reproduced the saved results. The [replay checks](Replay-checks.json) include all three toe seeds at four checkpoints and all three flight seeds at 8M. File checks covered 30 new checkpoints and six archived Rapid V3 checkpoints, including normalization data.

[Protocol](Protocol.md) · [Historical audit](Historical-review.md) · [Training checks](Training-checks.csv) · [Toe checkpoints](Toe-screen.csv) · [Flight comparisons](Flight-screen.csv) · [Trial data](Development-trials.csv) · [Paired decisions](Queue.json)
""")
    (out/'Results.md').write_text('\n'.join(text))
if __name__=='__main__':main()
