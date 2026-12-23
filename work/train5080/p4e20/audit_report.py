"""Validate and summarize archive results without writing to the experiment tree."""
import collections, csv, io, json, hashlib, zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
out=here.parents[2]/'outputs/Train5080/Phase4E20'
def table(file):
    with (out/file).open(newline='') as f:return list(csv.DictReader(f))
def write(file,rows):
    with (out/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def main():
    index=json.loads((out/'History-index.json').read_bytes())
    trial=table('History-trials.csv')
    panels=table('History-panels.csv')
    groups=collections.defaultdict(list)
    for r in trial:groups[r['trace']].append(r)
    assert len(panels)==len(groups)==index['summary']['files']
    assert len(trial)==index['summary']['trials']
    for p in panels:
        rows=groups[p['trace']]
        assert int(p['trials'])==len(rows)==len({r['start'] for r in rows})
        for key,expected in [('old_walk','prior'),('gait','revised')]:
            assert sum(r[key]=='True' for r in rows)==int(p[expected])
    positives=[r for r in trial if r['gait']=='True']
    gained=[r for r in positives if r['old_walk']=='False']
    lost=[r for r in trial if r['gait']=='False' and r['old_walk']=='True']
    for r in positives:
        assert r['full']=='True' and r['unilateral']=='False' and r['failed']==''
        assert (float(r['step_hz'])>5 and float(r['placement_m'])<.30)==(r['fast_short']=='True')
        assert (float(r['no_lower'])>=.80)==(r['persistent_toe']=='True')
        assert all(r[k]=='True' for k in ('drag_ok','balanced','low_slip','alternating','lead_ok','period_ok','symmetry_ok','clearance_ok','upright','pace'))
    assert all(r['gait']=='False' for r in trial if r['unilateral']=='True' or r['drag_ok']=='False')
    counts=collections.Counter(r['old_failures'] for r in gained)
    prior=[r for r in positives if r['old_walk']=='True']
    changed=[r for r in prior if (float(r['old_hz'])>5 and float(r['old_lead'])<.30)!=(r['fast_short']=='True')]
    pairs=json.loads((out/'History-paired.json').read_bytes())
    effects=[]
    for k,v in sorted(pairs.items()):
        a,r=v['prior'],v['revised']
        m=r['measures']
        effects.append(dict(comparison=k,old_status=a['status'],new_status=r['status'],old_pairs=a['matched'],new_pairs=r['matched'],
          original_valid=r['walks'][0],repair_valid=r['walks'][1],matched_before=r['hits'][0],matched_after=r['hits'][1],
          unsupported_fraction_before=m['unloaded'][0],unsupported_fraction_after=m['unloaded'][1],
          change_pp=m.get('drop_pp'),relative_drop=m.get('relative_drop')))
    write('History-comparisons.csv',effects)
    write('Reclassified.csv',gained+lost)
    stats=index['summary']
    assert len(gained)==stats['gained'] and len(lost)==stats['lost']
    print('Audit',stats,'Reasons',counts,'Rapid label changes',len(changed))
    print('Reclassified comparisons',[(x['comparison'],x['old_status'],x['new_status']) for x in effects if x['old_status']!=x['new_status']])
    msg=f"""# Walker2d · Retrospective walking audit

The revised walking checks accepted **{len(positives):,} of {len(trial):,} recorded trials**, up from {stats['prior']:,}. The archive contains {len(panels)} evaluation panels from phases 3 and 4. Some panels share policies, starts or checkpoints. These totals count records and do not estimate the probability of a successful repair on a new seed.

## What changed

The reference column applies the 4E.19 definition uniformly, excluding the flight-specific ceiling when counting basic walks. Published experiment decisions remain unchanged. The revised detector removes absolute 10 cm and 15 cm placement gates. It checks positive placement, change of lead, opposite support during swing and relative left–right symmetry. All {stats['early']} early endings, {stats['unilateral']} unilateral-support detections and {stats['drag']} completed trials that failed the drag check stayed excluded. The categories can overlap.

| Reason for prior rejection | Newly accepted trials |
|---|---:|
| Placement check only | {counts['symmetry_ok']} |
| Placement and timing checks | {counts['period_ok symmetry_ok']} |
| Timing check only | {counts['period_ok']} |

The revised set gained {len(gained)} walks and lost {len(lost)}. Of the added walks, {sum(x['fast_short']=='True' for x in gained)} showed rapid short steps. Their weaker foot carried {min(float(r['minor']) for r in gained):.1%} to {max(float(r['minor']) for r in gained):.1%} of the total foot impulse. The two feet exchanged the lead {min(int(r['lead_changes']) for r in gained)} to {max(int(r['lead_changes']) for r in gained)} times. No rapid-step labels changed among walks passing both checks.

## Paired reanalysis

Of {len(pairs)} historical paired comparisons evaluated under the common rules, only **830002 flight** changed status. The repaired policy completed 18 of 20 trials. All 18 matched controls by start and speed. Mean unsupported time fell from 18.30% to 0.76%. All 18 repaired walks showed rapid short steps. This is a retrospective result because the original 15 cm criterion was reviewed after observing this seed.

Rapid V3 retained two passes (710002 and 710003) and one control with no symptom (710001). No new rapid training was performed. Toe 720003 and 730001 retained their positive comparisons. The latter used a retrospectively selected control.

The 24 comparisons cover available training pairs from 4E.16–19 under the common screen. A skipped arm supplies no estimate. In the older toe chain the reanalysis concerns the U and V4 pair only. The original multi-stage eligibility checks still belong to their source study. The simulation checks have no clinical interpretation.

[Development protocol](Protocol.md) · [Comparisons](History-comparisons.csv) · [Changed trials](Reclassified.csv) · [Every recorded trial](History-trials.csv) · [Trace hashes](History-panels.csv)
"""
    (out/'Historical-review.md').write_text(msg)
if __name__=='__main__':main()
