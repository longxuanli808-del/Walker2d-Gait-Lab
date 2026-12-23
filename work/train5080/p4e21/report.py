"""Turn verified trial, checkpoint and comparison tables into the development report."""
from datetime import datetime
import json, re
from verify_end import table,out,here,SEEDS
def count(k,n):
    return f"{k}/{n}" if int(n)>0 and k!='' else '—'
def valid_count(r,arm):
    return count(r['toe_'+arm],r['valid_'+arm]) if r['missing_'+arm]=='0' else '—'
def change(r,field,fmt='.2f'):
    vals=[r[field+'_'+arm] for arm in ('T0','T1')]
    if not all(vals):return '—'
    return ' → '.join(format(float(x),fmt) for x in vals)
def line(*fields):
    return '| '+' | '.join(map(str,fields))+' |'
def main():
    q=json.loads((out/'Queue.json').read_bytes())
    checks=json.loads((out/'Replay-checks.json').read_bytes())
    assert q['status']=='done' and len(q['cases'])==2 and q['actual_steps']==16_000_000
    assert len(checks)==16 and sum(r['trials'] for r in checks)==320
    assert (here/'src/Protocol.md').read_bytes()==(out/'Protocol.md').read_bytes()
    dt=datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])
    data=table('Toe-screen.csv')
    assert len(data)==8
    final=[r for r in data if r['steps']=='8000000']
    assert [int(r['seed']) for r in final]==list(SEEDS)
    early=table('Early-endings.csv')
    assert len(early)==4 and all(r['seed']=='842001' and float(r['height_m'])<float(r['height_min'])==.8 and r['angle_failed']=='False' for r in early)
    assert [r['matches'] for r in final]==['20','16']
    assert all(r['fast_short_T0']=='0' and r['fast_short_T1']==r['matches'] and r['matched_toe_T1']=='0' for r in final)
    assert all(r['fast_short']=='True' for r in table('Development-trials.csv') if r['arm']=='T1' and r['gait']=='True')
    valid=sum(r['decision']=='passed' for r in final)
    text=[f"""# Walker2d · Persistent toe support · 4E.21

**{valid} of 2 paired repairs passed at 8 million steps.** Both controls showed persistent toe support on 20 of 20 valid walks. The two repairs trained concurrently for a total of {q['actual_steps']:,} new steps in {dt}. Available system memory stayed at or above {q['min_free_ram_gib']:.1f} GiB at the recorded checks.

**All 36 matched repairs lost the persistent toe pattern and developed rapid short steps.** Seed 842001 also lost four valid walks. The pass decision applies only to the specified toe target.

## Primary endpoint

T0 is the archived 4E.20 control. T1 is the paired repair using the existing 4E.19 heel reward. Each model was tested from the same 20 development starts. The paired columns include only walks that passed in both arms with identical initial states and at most 0.20 m/s difference in mean speed.

| Seed | Valid T0 | Valid T1 | Persistent toe among valid T1 | Matched pairs | Paired toe T0 | Paired toe T1 | Decision |
|---|---:|---:|---:|---:|---:|---:|---|"""]
    for r in final:
        n=r['matches']
        text.append(line(r['seed'],r['valid_T0']+'/20',r['valid_T1']+'/20',valid_count(r,'T1'),n,
                         count(r['matched_toe_T0'],n),count(r['matched_toe_T1'],n),r['decision']))
    text.append("""
Each arm must have at least 16 valid walks with complete heel measurements. At least 10 valid pairs are required. At least 30% of the valid and matched control walks must be affected. No more than 10% of matched T1 walks may be affected. A dash indicates an unavailable estimate.
""")
    text.append("""
All valid repair walks matched their control by start and speed. In the [four early endings](Early-endings.csv) for 842001, torso height fell below the 0.80 m limit between 0.968 and 1.080 seconds. Torso angle remained within bounds. These attempts count against the walking threshold and have no toe label.

## Rapid short steps

The detector requires more than five steps per second and a median foot separation below 30 cm at touchdown. This behavior was absent in both sets of matched controls. Every valid repair walk exhibited it at all four checkpoints, including the first one at 2M. These two independent toe experiments do not track a policy previously repaired for short steps. This finding documents a newly observed behavior in the paired comparisons and cannot establish recurrence after a prior repair.

| Seed | Mean cadence (steps/s) | Mean touchdown separation (cm) |
|---|---:|---:|""")
    for r in final:
        length=' → '.join(f"{float(r['placement_m_'+arm])*100:.2f}" for arm in ('T0','T1'))
        text.append(line(r['seed'],change(r,'step_hz'),length))
    text.append("""
## Matched measurements

Heel height is the mean across trials of the median height during loaded samples. Missed lowering is the mean fraction of eligible stances lacking heel lowering on the more affected foot in each trial. A trial counts as affected when that fraction reaches 80%. Heel lowering requires at least two consecutive loaded samples at or below 2 cm. The detector infers heel position geometrically and measures total foot load. It cannot directly measure pressure at the heel.

| Seed | Heel height (cm) | Missed lowering | Speed (m/s) | Rapid steps (trials) | Unsupported time | Hard landings (trials) |
|---|---:|---:|---:|---:|---:|---:|""")
    for r in final:
        text.append(line(r['seed'],change(r,'heel_cm'),change(r,'no_lower','.1%'),change(r,'post_speed'),
                         change(r,'fast_short','.0f'),change(r,'unloaded','.2%'),change(r,'hard_landing','.0f')))
    text.append("""
Arrows show T0 followed by T1. Rapid steps, unsupported time and hard landings are secondary observations and cannot veto a toe repair.

## Training checkpoints

The 2M, 4M and 6M results are descriptive. All checkpoints use the same starts. No intermediate model can replace the 8M endpoint.

| Seed | Step | Valid T1 walks | Affected T1 walks among valid walks | Matched pairs | Paired T0 affected | Paired T1 affected |
|---|---:|---:|---:|---:|---:|---:|""")
    for r in data:
        n=r['matches']
        text.append(line(r['seed'],str(int(r['steps'])//1000000)+'M',r['valid_T1']+'/20',valid_count(r,'T1'),n,
                         count(r['matched_toe_T0'],n),count(r['matched_toe_T1'],n)))
    text.append("""
## Scope and reproducibility

The two training seeds were selected because their controls passed the walking screen and exhibited the target symptom on this same set of starts. A third screened seed, 841001, had zero valid baseline walks and remains in the [baseline results](../Phase4E20/Results.md). This comparison estimates repair performance conditional on the selected baselines. Generalization to new seeds remains open.

Each T1 model started from step zero with its own paired initialization and reset stream. The first 6,400 transitions matched the corresponding T0 rollout, including rewards, before the extra heel term took effect. Both arms used 128 environments, 1,252 PPO iterations, 312,520 optimizer updates and a reload of their own 2M checkpoint with optimizer and normalization. The controls were kept unchanged. Recomputing 320 recorded trajectories across 16 panels reproduced the recorded scores. Both the paired decision and the training records passed independent consistency checks.

[Protocol](Protocol.md) · [Comparisons](Toe-screen.csv) · [Gait checks](Gait-checks.csv) · [Matched pairs](Matched-pairs.csv) · [All trials](Development-trials.csv) · [Training checks](Training-checks.csv) · [Raw trace verification](Replay-checks.json) · [Queue record](Queue.json)
""")
    report='\n'.join(text)
    for target in re.findall(r'\]\(([^)]+)\)',report):assert (out/target).is_file(),target
    (out/'Results.md').write_text(report,encoding='utf8')
if __name__=='__main__':main()
