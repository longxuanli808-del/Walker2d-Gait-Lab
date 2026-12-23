"""Post-screen descriptive comparisons. Never feed rows back to the experiment."""
from pathlib import Path
import json,csv,hashlib,statistics
root=Path(__file__).resolve().parents[3]/'outputs'/'Train5080'/'Phase4D'
review=root/'Review'
def read(p):
    with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def count(rows,key):
    return sum(r[key]=='True' for r in rows)
def avg(rows,key):
    return statistics.mean(float(r[key]) for r in rows)
for x in read(review/'Inputs.csv'):
    assert hashlib.sha256((Path(__file__).resolve().parents[1]/x['path']).read_bytes()).hexdigest()==x['sha256']
h=read(review/'Episodes.csv')
d=read(root/'Phase4D-Episodes.csv')
extra=read(review/'Additional-Calibration.csv')
b=[r for r in h if r['label']=='s101-B-10M']
p9=[r for r in h if r['label']=='s6103-load1-10M']
i0,i1=([r for r in d if r['seed']=='7302' and r['arm']==arm] for arm in ('R0','R1'))
g=[r for r in i0 if r['gait']=='True']
assert len(h)==720 and count(h,'gait')==0 and count(h,'previous_pass')==359
assert len(b)==len(p9)==len(extra)==len(i0)==len(i1)==20
assert count(extra,'gait')==0 and count(extra,'legacy_gait')==19
assert len(g)==18 and count(g,'fast_short')==18 and count(g,'hard_landing')==0
assert count(i1,'gait')==0 and all(float(t['right_ahead'])==1 for t in p9)
geom=json.loads((review/'Geometry-Check.json').read_bytes())
assert geom['script_sha256']==hashlib.sha256(Path(__file__).with_name('verify_positions.py').read_bytes()).hexdigest()
for r in geom['rows']:
    f=next((Path(__file__).resolve().parents[1]/x['path'] for x in read(review/'Inputs.csv') if x['path'].endswith('/'+r['fit']+'.npz')),Path(__file__).parent/'archive/results/p4d01/diagnostics'/(r['fit']+'.npz'))
    assert hashlib.sha256(f.read_bytes()).hexdigest()==r['source_sha256']
    assert max(r['max_foot_x_error_m'],r['max_floor_height_error_m'])<1.e-10
lines=['# How to interpret the walking screen','',
  'The [archive audit](Walking-Audit.md) covers 720 trials from 38 checkpoints. Each trial begins with a reset. The same trained policy can supply many trials. The revised screen requires every check to pass in the same trial. Of 696 trials that lasted eight seconds, 359 passed their original screens and zero met all revised conditions. This result alone cannot establish the accuracy of the new screen.','',
  '## Similar speeds can mask different movements','',
  'Each row describes 20 trials. The table averages post-warm-up speed, the number of sustained changes of leading foot during seven seconds, and each foot’s median landing position relative to the opposite foot. A negative sign means landing behind the other foot.','',
  '| Data | Model | Speed (m/s) | Lead changes | Right (cm) | Left (cm) | Passed all checks |',
  '|---|---|---:|---:|---:|---:|---:|']
for origin,name,rows in [('Archive','Phase 3 B101, 10M',b),('Archive','Phase 4 pair 9, R1',p9),('New','Impact pilot R0',i0),('New','Impact pilot R1',i1)]:
    assert count(rows,'full')==20
    lines.append(f"| {origin} | {name} | {avg(rows,'post_speed'):.2f} | {avg(rows,'lead_changes'):.1f} | {100*avg(rows,'step_r'):.1f} | {100*avg(rows,'step_l'):.1f} | {count(rows,'gait')}/20 |")
lines+=['',
  f"**Phase 3.** B101 alternated consistently. Its relative left–right placement difference averaged {100*avg(b,'step_asym'):.1f}% against an exploratory 25% ceiling. It also triggered the low-foot-motion flag. Low clearance can occur without ground contact. A review of this motion is needed before calling it dragging.",
  '', '**Phase 4.** The pair 9 candidate kept its right foot ahead throughout all 20 measured intervals. The support foot can change without the feet exchanging positions. The older screen allowed this behavior.',
  '',f"**New impact pilot.** All 18 passing R0 trials showed short, fast steps. Their mean cadence was {avg(g,'step_hz'):.2f} steps/s with a mean trial-median separation of {100*avg(g,'placement_m'):.1f} cm. None exceeded the hard-landing threshold. The proposed change produced no passing R1 trials. A paired impact estimate is unavailable. The cadence observation is exploratory and cannot replace the planned cadence comparison.",
  '', '## Independent checks and limitations','',
  'The [geometry check](Geometry-Check.json) compared the two foot centers and lower edges with native MuJoCo geometry over 80,080 recorded poses from these four sets. The maximum absolute difference was below 10⁻¹⁰ m. Agreement supports the coordinate calculation. Thresholds and the interpretation of natural gait still need human review.',
  '', 'A [separate calibration](Additional-Calibration.csv) tested four additional checkpoints from the same B101 fit at five shared fresh starts each. Nineteen of these 20 trials passed the Phase 3 screen. All 20 missed the stricter placement and near-floor checks. Neither these 20 trials nor any [new pilot](../Phase4D-Report.md) contribute to the historical 720.',
  '', 'Checks on natural movement, success at reducing one target behavior, and recurrence after another edit answer separate questions. This analysis measures the first and screens candidates for the second. Recurrence remains untested.']
(review/'Interpretation.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

