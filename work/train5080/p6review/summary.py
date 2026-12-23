from pathlib import Path
import json,csv,math,hashlib
from statistics import mean
src=Path(__file__).resolve().parents[3]/'outputs/Train5080'
dst=src/'Phase6-Review'
def read(f):return json.loads(f.read_bytes())
report=['# Matched checkpoint review','',
'**Both staged Phase 5 policies met the threshold at 10M additional steps.** The matched continuous Phase 6 policies missed it. Each comparison reused the same 20 development starts, including ten slow-first and ten fast-first schedules. Each direction has a single training seed. The staged training schedule changes simulator starts and resets random streams, so the difference cannot identify one cause.','',
'| Case | Schedule | New steps | Input gain | Walk /20 | Joint /20 | Faults / walks | MAE (m/s) | Gap (m/s) | Ends before 2 s |',
'|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
allrows=[]
for t,g in [('Rapid',125),('Toe',200)]:
    part=read(dst/t/'progress.json')
    assert part['status']=='done'
    def check(data):
        assert all(r['joint']==bool(r['gait'] and r['symptom'] is False and r['mae_m_s']<=.15 and r['response_m_s']>=.15) for r in data['rows'])
        assert data['joint']==sum(r['joint'] for r in data['rows'])
        assert data['tracking']==sum(r['tracking'] for r in data['rows'])
        assert data['walking']==sum(r['gait'] for r in data['rows'])
        ws=[r for r in data['rows'] if r['gait']]
        if ws:
            for col in ['mae_m_s','response_m_s']:
                assert math.isclose(mean(r[col] for r in ws),data[col],abs_tol=1e-8)
        return [(r['start'],r['order'],r['initial_hash']) for r in data['rows']]
    ref=read(src/'Phase6-Check'/t/f'New-{g}/score.json')
    p=check(ref)
    conditions=[]
    for run in part['trials']:
        f=dst/t/run['arm']/'score.json'
        assert hashlib.sha256(f.read_bytes()).hexdigest()==run['hash']
        data=read(f)
        assert check(data)==p
        mode,steps,gain=run['arm'].split('-')
        conditions.append((mode,int(steps[:-1]),int(gain),data))
    for gg in (g,100):
        data=read(src/'Phase6-Check'/t/f'New-{gg}/score.json')
        assert check(data)==p
        conditions.append(('P6',10,gg,data))
    for mode,m,gg,d in sorted(conditions,key=lambda x:(x[0],x[1],-x[2])):
        name={'P5':'Staged','P6':'Continuous'}[mode]
        early=sum(r['steps']<250 for r in d['rows'])
        report.append(f"| {t} | {name} | {m}M | {gg/100:g}× | {d['walking']} | {d['joint']} | {d['symptom_n']}/{d['walking']} | {d['mae_m_s']:.4f} | {d['response_m_s']:.4f} | {early} |")
        for r in d['rows']:
            allrows.append(dict(case=t,schedule=name,steps=m*1000000,gain=gg/100,**{k:r[k] for k in ('start','order','initial_hash','full','gait','symptom','mae_m_s','response_m_s','joint')},duration_s=r['steps']/125))
report+=['','Rapid uses a gain of 1.25 and Toe uses 2. Unit gain is a diagnostic. At 10M, the staged Rapid score changed from 4 to 17 joint passes when the input gain changed. The staged Toe score changed from 0 to 20. The commanded speeds and thresholds stayed fixed.','',
'Joint success requires valid walking without the original fault, MAE at most 0.15 m/s and speed gap at least 0.15 m/s in the same trial. A pass requires 16 joint successes and complete fault measurements on at least 16 valid walks with a fault rate of at most 10%. Mean values use valid walks only. The first command change occurs at 2 seconds.','',
'The [trial table](Trials.csv) combines 320 newly scored trials with 80 prior 10M evaluations on the same development starts. No new training or formal history tests are counted in this review.']
(dst/'Summary.md').write_text('\n'.join(report)+'\n')
with (dst/'Trials.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=allrows[0].keys());w.writeheader();w.writerows(allrows)
print(len(allrows))
