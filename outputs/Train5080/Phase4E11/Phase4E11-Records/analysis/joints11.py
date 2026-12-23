"""Audit loaded Walker2d postures using the two prior archives. Offline, no model fitting."""
from pathlib import Path
from statistics import mean, median
import csv
import io
import hashlib
import json
import sys

import numpy as np

sys.dont_write_bytecode = True

import argparse
args = argparse.ArgumentParser(description='Use two trusted previous archives on this computer.')
args.add_argument('recent',type=Path,help='Extracted Phase 4E.10 archive directory')
args.add_argument('earlier',type=Path,help='Extracted Phase 4E.7 archive directory')
options = args.parse_args()
RECENT = options.recent.resolve(strict=True)
EARLIER = options.earlier.resolve(strict=True)

OUT=Path(__file__).resolve().parent/'rebuilt'
OUT.mkdir(exist_ok=True)
MANIFEST = json.loads((RECENT/'manifest.json').read_bytes())
sys.path.insert(0,str(RECENT/'training/p4e10'))
for script in ['heel.py','stride.py']:
    rel='training/p4e10/'+script
    assert hashlib.sha256((RECENT/rel).read_bytes()).hexdigest()==MANIFEST[rel]
import heel
import stride

DATA = {
    'C': 'heel0-0S-hold',
    'U +2M': 'heel0-2000000S-hold',
    'H +2M': 'heel1-2000000S-hold',
    'U +10M': 'heel0-10000000S-hold',
    'H +10M': 'heel1-10000000S-hold',
    'B 6M': 'cadence0-6M',
}
METRICS = ('torso','hip','knee','ankle','pitch','root_cm','root_term','torso_loss','thigh_loss','shin_loss','heel_cm','toe_cm')
HEIGHT_LIMIT = 1.23


def checked(p):
    data = p.read_bytes()
    if p.is_relative_to(RECENT):
        assert hashlib.sha256(data).hexdigest()==MANIFEST[p.relative_to(RECENT).as_posix()]
    return data


def verify_anchor_geometry():
    # Distances between rounded anchors recorded directly using MuJoCo mj_fwdPosition.
    shot = RECENT/'results/p4e10/heel1-47401/clip-10000000.json'
    frames=json.loads(checked(shot))['frames']
    assert len(frames)==200
    lengths=[]
    for r in frames:
        for leg in r['legs']:
            lengths.append([np.linalg.norm((np.array(r['shoulder'])-r['hip'])/2),
                            np.linalg.norm(np.array(leg[0])-r['hip']),
                            np.linalg.norm(np.array(leg[1])-leg[0]),
                            np.linalg.norm(np.array(leg[3])-leg[1])])
    err = np.max(np.abs(np.array(lengths)-[.2,.45,.5,.2]))
    assert err<2e-5
    return float(err)


def samples(q,leg):
    i=3+3*leg
    torso, hip, knee, ankle = q[:,[2,i,i+1,i+2]].T
    thigh = torso-hip
    shin = thigh-knee
    pitch = shin-ankle
    root = 100*q[:,1]
    costs = [20*(1-np.cos(torso)),45*(1-np.cos(thigh)),50*(1-np.cos(shin))]
    h = root-121+sum(costs)
    toe = h-20*np.sin(pitch)
    cols = [*np.degrees([torso,hip,knee,ankle,pitch]),root,root-121,*costs,h,toe]
    return dict(zip(METRICS,cols))


def extract_intervals(force, h):
    # Candidate within each stance has the lowest maximum over two loaded samples.
    rows=[]
    for begin, end in stride._stances(force):
        if begin==0 or end==len(force):
            continue
        lo, hi=(begin+3)//4,(end+3)//4
        mask=force[lo*4:hi*4:4]>=.05
        candidates = np.where(mask[1:] & mask[:-1])[0]+lo
        if not len(candidates):
            continue
        pair = int(candidates[np.argmin(np.maximum(h[candidates],h[candidates+1]))])
        limiting = pair + int(h[pair+1]>h[pair])
        rows.append((pair,limiting))
    return rows


def analyze(code,tag):
    old=code=='B 6M'
    base=(EARLIER/'results/p4e07' if old else RECENT/'results/p4e10')/'diagnostics'/('s47401-'+tag)
    score=json.loads(checked(base.with_suffix('.scores.json')))
    meta=json.loads(checked(base.with_suffix('.json')))
    assert meta['label']==score['label']==base.name
    blob=checked(base.with_suffix('.npz'))
    assert hashlib.sha256(blob).hexdigest()==meta['sha256']
    first=460000 if old else 510000
    assert [r['start'] for r in score['episodes']]==meta['starts']==list(range(first,first+20))
    rows=[]; loaded=[]; residual=[]
    with np.load(io.BytesIO(blob),allow_pickle=False) as trace:
        for r,source in zip(score['episodes'],meta['episodes']):
            assert (r['start'],r['initial_hash'])==(source['start'],source['initial_hash'])
            if not r['gait']:
                continue
            assert r['full'] and r['steps']==1000
            key=str(r['start'])
            q=trace['p'+key].astype('f8')
            z=trace['f'+key].astype('f8')
            test=heel.inspect(r.copy(),q,z)
            if not old:
                assert all(abs(r[field]-test[field])<1e-10 for field in heel.FIELDS)
            q=q[125:1000]
            load=z[500:,:2]
            h,ang=heel._geometry(q)
            low=stride._kinematics(q)[1]
            for leg,side in enumerate(('r','l')):
                stats=samples(q,leg)
                active=load[::4,leg]>=.05
                np.testing.assert_allclose(stats['heel_cm'],h[:,leg]*100,atol=1e-10)
                np.testing.assert_allclose(stats['pitch'][active],ang[active,leg],atol=1e-10)
                edge=np.minimum(stats['heel_cm'],stats['toe_cm'])
                np.testing.assert_allclose(edge,low[:,leg]*100,atol=1e-10)
                assert np.all(stats['heel_cm']>=stats['root_term']-1e-9)
                loaded.extend(q[active,1]);residual.extend(edge[active])
                pairs=extract_intervals(load[:,leg],h[:,leg])
                np.testing.assert_allclose([h[b,leg] for _,b in pairs],heel._stance_levels(load[:,leg],h[:,leg]),atol=1e-12)
                assert len(pairs)==test['stances_'+side]
                assert sum(h[b,leg]>.02 for _,b in pairs)==test['missed_lower_'+side]
                for a,b in pairs:
                    rows.append(dict(model=code,start=r['start'],side=side,pair_begin=125+a,limiting_sample=125+b,
                                     lowered=int(h[b,leg]<=.02),**{k:float(v[b]) for k,v in stats.items()}))
    assert len(rows)>0 and len(loaded)>0
    return dict(episodes=score['episodes'],rows=rows,loaded=np.array(loaded),edge=np.array(residual))


def mean_profile(doc,ids):
    per_start=[{k:mean(r[k] for r in doc['rows'] if r['start']==start) for k in METRICS} for start in ids]
    agg={k:mean(r[k] for r in per_start) for k in METRICS}
    assert abs(agg['torso']-agg['hip']-agg['knee']-agg['ankle']-agg['pitch'])<1e-8
    assert abs(agg['root_term']+agg['torso_loss']+agg['thigh_loss']+agg['shin_loss']-agg['heel_cm'])<1e-8
    return agg


def build():
    assert __debug__
    heel.selftest()
    stride.selftest()
    err=verify_anchor_geometry()
    data={name:analyze(name,tag) for name,tag in DATA.items()}
    current=list(DATA)[:-1]
    ids=[]
    for items in zip(*(data[k]['episodes'] for k in current)):
        assert len({(r['start'],r['initial_hash']) for r in items})==1
        speeds=[r['post_speed'] for r in items if r['gait']]
        if len(speeds)==len(items) and max(speeds)-min(speeds)<=.20:
            ids.append(items[0]['start'])
    assert len(ids)==11
    reference=[r['start'] for r in data['B 6M']['episodes'] if r['gait']]
    profiles={name:mean_profile(doc,ids if name in current else reference) for name,doc in data.items()}
    endpoint=data['H +10M']
    assert len(endpoint['rows'])==411 and len(endpoint['loaded'])==15431 and endpoint['loaded'].min()>1.23
    assert len(reference)==20 and all(x['lowered'] for x in data['B 6M']['rows'])
    before=profiles['H +2M']; after=profiles['H +10M']
    d={k:after[k]-before[k] for k in METRICS}
    intro=[
        '# Walker2d · Why the trained walker stays on its toes','',
        'Phase 4E.11 · Pre-training posture diagnosis · Training seed 47401','',
        f'**The torso stayed too high to permit a 2 cm heel clearance.** The H +10M walker passed 18 of 20 trials. Across {len(endpoint["loaded"]):,} loaded foot samples in those walks, its lowest torso root was {100*endpoint["loaded"].min():.2f} cm above the floor. At that height even a fully vertical leg leaves at least {100*endpoint["loaded"].min()-121:.2f} cm under the heel. Across {len(endpoint["rows"])} complete usable stances the closest sustained clearance was {min(r["heel_cm"] for r in endpoint["rows"]):.2f} cm.','',
        'A reward for lowering the heel by changing the ankle angle alone could miss the root-height constraint. Test gradual lowering of the torso under support together with lower toe-down pitch. Preserve speed, trunk orientation, side-to-side alternation, step length and support checks. A lower torso alone cannot establish a correction.','',
        '## Geometry and observed loading','',
        'For upright torso angle T, thigh angle A and shin angle B relative to vertical, the modeled rear clearance in centimetres is','',
        '`heel = root_z − 20 cos(T) − 45 cos(A) − 50 cos(B) − 6 ≥ root_z − 121`','',
        'The root is the torso reference point. A heel height of 2 cm or less requires a root at or below 123 cm. The posture may still prevent lowering when this necessary condition holds. The ankle rotates the foot around the rear endpoint. At a fixed root and fixed upper-leg and lower-leg orientations it changes toe pitch without moving that endpoint. Ground contact can couple the angles and root height over time.','',
        '| Model | Walks | Root range under load (cm) | Foot samples at root ≤123 cm | Lowered stances | Lowest / median sustained height (cm) |',
        '|---|---:|---:|---:|---:|---:|']
    for name,doc in data.items():
        levels=[r['heel_cm'] for r in doc['rows']]
        roots=doc['loaded']
        intro.append(f'| {name} | {sum(r["gait"] for r in doc["episodes"])}/20 | {roots.min()*100:.2f}–{roots.max()*100:.2f} | {np.count_nonzero(roots<=HEIGHT_LIMIT):,}/{len(roots):,} | {sum(x["lowered"] for x in doc["rows"])}/{len(levels)} | {min(levels):.2f} / {median(levels):.2f} |')
    intro.extend(['',
        'C is the shared policy at 8M. U kept the C reward. H added the heel term. Added steps count from C. These five policies use the prior Phase 4E.10 evaluation starts 510000–510019. The B 6M row is a historical posture reference from Phase 4E.7 cadence0, evaluated on different starts 460000–460019. It shows that heel lowering is feasible in this simulator. Its measurements do not estimate the reward effect. Negative heights reflect simulated contact penetration.','',
        '## Joint angles at each stance’s best sustained heel position','',
        f'The five policies passed at comparable speeds on the same {len(ids)} starts. The speed range within each start was at most 0.20 m/s. Values below first average the complete stances of a trial across both feet, then give each matched trial equal weight. The historical reference uses its own {len(reference)} walks.','',
        'All angles use the signed model coordinates in degrees. Positive foot pitch points the toes down. With Hip, Knee and Ankle denoting relative joint angles, A = T − Hip, B = A − Knee, and foot pitch = T − Hip − Knee − Ankle.','',
        '| Model | Torso | Hip | Knee | Ankle | Foot pitch |',
        '|---|---:|---:|---:|---:|---:|'])
    for name,row in profiles.items():
        intro.append(f'| {name} | '+' | '.join(f'{row[k]:+.2f}°' for k in ['torso','hip','knee','ankle','pitch'])+' |')
    intro.extend(['',
        f'Between H +2M and H +10M, toe-down pitch changed by **{d["pitch"]:+.2f}°**. The signed contributions were torso {d["torso"]:+.2f}°, hip {-d["hip"]:+.2f}°, knee {-d["knee"]:+.2f}° and ankle {-d["ankle"]:+.2f}°. These values describe geometry at each stance’s limiting sample. They cannot establish which reward or joint caused the change.','',
        '## Decomposition of sustained heel clearance','',
        'Each angle adds a height cost equal to the relevant segment length times (1 − cosine of the angle). The first four numeric columns sum to the final clearance, apart from rounding. The ankle has no direct height term at fixed upstream pose.','',
        '| Model | Root minus 121 (cm) | Torso cost | Thigh cost | Shin cost | Heel (cm) |',
        '|---|---:|---:|---:|---:|---:|'])
    for name,row in profiles.items():
        intro.append(f'| {name} | '+' | '.join(f'{row[k]:.3f}' for k in ['root_term','torso_loss','thigh_loss','shin_loss','heel_cm'])+' |')
    intro.extend(['',
        f'The matched change from H +2M to H +10M was {d["heel_cm"]:+.2f} cm. The root-height contribution was {d["root_term"]:+.2f} cm and the three angular costs together contributed {d["heel_cm"]-d["root_term"]:+.2f} cm.','',
        '## Measurement checks','',
        '- Use only passing eight-second trials. The first second is excluded. Each loaded foot contributes one observation per 125 Hz sample with force at least 5% of body weight. Both feet can count at a given time. These observations are correlated within each trial.',
        '- Each usable full stance contributes the lowest two-consecutive-sample maximum with both samples loaded. A stance is lowered at 2 cm or less. The higher of those two samples provides the joint coordinates. Averages in this report therefore differ from the primary report’s medians over all loaded samples.',
        f'- Distances measured from 400 recorded MuJoCo leg poses match the 20 cm torso offset, 45 cm thigh, 50 cm shin and 20 cm foot, with a maximum rounding discrepancy of {err*1000:.3f} mm. The 6 cm capsule radius follows the archived detector. The reconstructed lower foot edge and stance minima match the stored scoring implementation.',
        '- A foot-level load does not measure pressure directly beneath its heel. Archived evaluation poses cannot establish how frequently a reward was earned during training.',
        '- Matched starts were '+', '.join(map(str,ids))+'.',
        '- [Stance records](Joint-Stances.csv) include zero-based sample indices, joint angles in degrees and height terms in centimetres. The underlying inputs are the archived diagnostic records of 4E.10 and 4E.7.',''])
    records=[r for d in data.values() for r in d['rows']]
    io_csv=io.StringIO(newline='')
    writer=csv.DictWriter(io_csv,fieldnames=list(records[0]))
    writer.writeheader();writer.writerows(records)
    (OUT/'Joint-Stances.csv').write_bytes(io_csv.getvalue().encode())
    (OUT/'Joint-Diagnosis.md').write_bytes('\n'.join(intro).encode())
    print('Verified',len(data)*20,'episodes,',len(records),'stance records and',len(ids),'common starts.')


if __name__=='__main__':
    build()
