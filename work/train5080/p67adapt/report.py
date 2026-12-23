"""Recompute adaptation pilot decisions and present per-episode outcomes in English."""
import csv, json, hashlib
from pathlib import Path
from statistics import mean
from datetime import datetime

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'outputs/Train5080'
P=OUT/'Phase5-Adapt'
D=OUT/'Phase67-Adapt'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def fmt(items):
    return f"{mean(items):.4f}" if items else '—'

def audit():
    for root,src in ((P,HERE.parent/'p5adapt/src'),(D,HERE/'src')):
        for key,h in read(root/'manifest.json').items():
            assert sha(src/key)==h,key
    q=read(P/'results.json')
    assert q['status']=='done' and q['verified_steps']==12_000_000
    assert q['manifest']==sha(P/'manifest.json')
    assert q['baseline_sha256']==sha(P/'baseline/summary.json')
    archive=read(P/'baseline/summary.json')
    delta=datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])
    report=['# Walker2d · Speed adaptation from completed repairs','',
       f'Three paired cases, six fits, 12 million new transitions. The pilot ran for {delta} including evaluation.',
       '','The three repaired policies passed the zero-update check with the new command input. '
       'We evaluated each pair on the same 20 new starts. The trials describe one training seed per case.',
       '','| Case | Fit | Full 8 s | Walk | Keep | Speed error | Fast − slow | Track | Joint | Fit check |',
       '|---|---|---:|---:|---:|---:|---:|---:|---:|---|']
    detail=[]; records=[]
    for i,(track,seed) in enumerate([('Rapid',710002),('Toe',840001),('Flight',830002)],1):
        assert archive[track]['passed'] and archive[track]['expanded_passed']
        panels=[]; check=q['cases'][track]
        gate=read(D/(track+'.gate.json'))
        assert gate['eligible']==check['passed']
        for fit in ['Preserve','Respond']:
            key=f'{track}-{fit}'; folder=P/key
            j=q['jobs'][key]; cfg=read(folder/'config.json'); s=read(folder/'state.json')
            t=read(folder/'score.json'); rows=t['rows']
            assert s['seed']==cfg['seed']==seed and s['steps']==2_000_000
            assert cfg['lr']==.000075 and cfg['envs']==128 and cfg['batch_size']==256 and cfg['epochs']==10
            assert cfg['edit']['speed_weight']==int(fit=='Respond') and cfg['edit']['motion_weight']==0
            assert s['iterations']==313 and s['adam_steps']-s['initial_adam']==78130
            assert [x['steps'] for x in read(folder/'checkpoints.json')]==[0,505600,1004800,1504000,2000000]
            assert t['trace_sha256']==read(folder/'summary.json')['trace_sha256']
            assert [x['start'] for x in rows]==[55_000_000+i*10_000+n for n in range(20)]
            panels.append([(x['start'],x['initial_hash'],x['order']) for x in rows])
            walks=[r for r in rows if r['gait']]
            for r in rows:
                track_ok = r['gait'] and r['mae_m_s']<=.15 and r['response_m_s']>=.15
                kept = r['gait'] and r['symptom'] is False
                assert (r['maintained'],r['tracking'],r['joint'])==(kept,track_ok,kept and track_ok)
                records.append(dict(case=track,seed=seed,fit=fit,**{k:r.get(k) for k in (
                    'start','order','steps','full','gait','symptom','maintained','mae_m_s','response_m_s',
                    'tracking','joint','post_speed','unloaded','step_hz','placement_m','no_lower','terminated',
                    'period_cv','symmetry_ok','drag_ok','fast_short','persistent_toe','excess_flight')}))
            w=len(walks); k=sum(r['maintained'] for r in rows); full=sum(r['full'] for r in rows)
            tr=sum(r['tracking'] for r in rows); jo=sum(r['joint'] for r in rows)
            hits=sum(r['symptom'] is True for r in walks)
            assert [w,k,tr,jo,hits]==[j[x] for x in ('walking','maintained','tracking','joint','symptom_n')]
            success=(w>=16 and k+hits==w and hits*10<=w) if fit=='Preserve' else jo>=16
            assert success==check[fit.lower()]
            err,resp=([r[x] for r in walks] for x in ['mae_m_s','response_m_s'])
            report.append(f"| {track} {seed} | {fit} | {full} | {w} | {k} | {fmt(err)} | {fmt(resp)} | {tr} | {jo} | {'Pass' if success else 'Fail'} |")
            print(key,full,w,k,fmt(err),fmt(resp),tr,jo,success)
            detail.append(f"| {track} | {fit} | {20-full} | {full-w} | {hits}/{w} | {sum(x<=.15 for x in err)} | {sum(x>=.15 for x in resp)} |")
        assert panels[0]==panels[1]
        for h in ['initial','common_rollout','first_rollout']:
            assert q['jobs'][track+'-Preserve'][h]==q['jobs'][track+'-Respond'][h]
    downstream=read(D/'results.json')
    assert downstream['status']=='done' and downstream['manifest']==sha(D/'manifest.json')
    assert all(downstream['tracks'][t]['gate']==read(D/(t+'.gate.json')) for t in q['cases'])
    if not any(x['passed'] for x in q['cases'].values()):
        assert len(downstream['jobs'])==12 and all(j['status']=='held' for j in downstream['jobs'].values())
    with (P/'Trials.csv').open('w',newline='',encoding='utf8') as f:
        wr=csv.DictWriter(f,fieldnames=list(records[0]));wr.writeheader();wr.writerows(records)
    report+=['','Each count uses 20 starts. Keep counts valid walks free of the target behavior. '
             'Speed error and fast minus slow are mean values in m/s among valid walks. '
             'Track requires a valid walk and both speed criteria. Joint also requires retention of the original repair.',
             '', '## What limited each fit','',
             '| Case | Fit | Early end | Completed but invalid gait | Target / valid | Error ≤ 0.15 | Response ≥ 0.15 |',
             '|---|---|---:|---:|---:|---:|---:|',*detail,'',
             'Preserve requires ≥16 walks, complete target measurements and ≤10% target events among valid walks. '
             'Respond requires ≥16 joint successes. Speed counts in the second table use valid walks. Failed walks cannot establish fault absence.',
             '', '## Eligibility for the comparison','']
    for t,c in q['cases'].items():
        gate=read(D/(t+'.gate.json'))
        report.append(f"- **{t}** · "+('Eligible' if gate['eligible'] else 'Held after failed checks for '+gate['reason']))
    report+=['', 'The pilot evaluates command learning under a specified reward. It does not measure the benefit of repair histories.',
             '','[Training plan](Protocol.md) · [Individual trials](Trials.csv) · [Raw decisions](results.json) · [Downstream design](../Phase67-Adapt/Protocol.md)','']
    (P/'Summary.md').write_text('\n'.join(report),encoding='utf8')
if __name__=='__main__':
    audit()
