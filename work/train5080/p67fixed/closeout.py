"""Verify final Phase 5 records locally and give one decision and two diagnostics per case."""
import csv,json,hashlib,statistics,sys
from pathlib import Path
from grab import OUT, HERE
P=OUT.parent/'Phase5-Fixed'
def get(p):return json.loads(p.read_bytes())
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def val(x):return 'n/a' if x is None else f'{x:.3f}'
def report():
    p5=get(P/'results.json');nextq=get(OUT/'results.json')
    assert p5['status']=='done' and nextq['status']=='done'
    assert p5['manifest']==hashfile(P/'manifest.json') and nextq['manifest']==hashfile(OUT/'manifest.json')
    assert hashfile(P/'baseline/summary.json')==p5['baseline_sha256']
    labels={'Rapid':'Rapid short steps','Toe':'Persistent toe support','Flight':'Excessive unsupported time'}
    sha={}
    for path,s in [(P,HERE.parent/'p5fixed/src'),(OUT,HERE/'src')]:
        for name,key in get(path/'manifest.json').items():assert hashfile(s/name)==key,name
    lines=['# Walker2d | Speed-command pilot and progression','',
        'Three fixed cases, one policy seed per case. The endpoints below are new measurements. '
        'Walk and Keep count trial outcomes, while each model was trained just once.','',
        '| Case | Preserve | Respond | Downstream status |','|---|---|---|---|']
    detailed=[];observations=[];nsteps=0;iters=0
    diag=[];count=0
    for t,name in labels.items():
        row=p5['cases'][t]
        gate=get(OUT/(t+'.gate.json'))
        assert gate['eligible']==row['passed']==nextq['tracks'][t]['gate']['eligible']
        assert all(row[k] for k in ['paired','baseline']) and gate['checks']['review']
        stages=[]
        for stage in ('Preserve','Respond'):
            key=t+'-'+stage;dest=P/key
            j=p5['jobs'][key]
            s=get(dest/'score.json');st=get(dest/'state.json');cfg=get(dest/'config.json')
            assert cfg['manifest']==p5['manifest'] and cfg['eval_starts']==s['starts']
            assert j['status']==st['status']=='done' and st['steps']==j['total']==cfg['steps']
            assert j['seed']==cfg['seed']==row['seed']
            assert len(s['rows'])==20 and s['commands'] and s['track']==t
            assert hashfile(dest/'score.json')==gate['feedback_sha256' if stage=='Preserve' else 'probe_sha256']
            updates=[json.loads(k) for k in (dest/'metrics.jsonl').read_bytes().splitlines()]
            assert len(updates)==st['iterations']==313*(j['total']//2_000_000)
            assert all(x['iterations']==i and x['used_minibatches']==x['planned_minibatches'] for i,x in enumerate(updates,1))
            assert updates[-1]['steps']==st['steps'] and sum(x['steps']%2_000_000==0 for x in updates)==st['steps']//2_000_000
            assert get(dest/'summary.json')['trace_sha256']==s['trace_sha256']
            nsteps+=st['steps'];iters+=len(updates);count+=len(s['rows'])
            walks=[];kept=0;tracks=0;joint=0
            for r in s['rows']:
                g=r['gait']
                good=g and r['symptom'] is False
                follow=g and r['mae_m_s']<=.15 and r['response_m_s']>=.15
                assert g==bool(r['basic_gait'] and (t!='Flight' or r['unloaded']<=.20))
                if g:
                    target={'Rapid':r['fast_short'],'Toe':r['persistent_toe'],'Flight':r['excess_flight']}[t]
                    assert r['symptom']==target
                    walks.append(r)
                kept+=int(good);tracks+=int(follow);joint+=int(good and follow)
                assert good==r['maintained'] and follow==r['tracking'] and (good and follow)==r['joint']
                observations.append(dict(case=t,seed=j['seed'],fit=stage,**{k:r.get(k) for k in ['start','order','full','terminated','steps','gait','symptom','maintained','mae_m_s','response_m_s','tracking','joint','post_speed','step_hz','placement_m','no_lower','unloaded','period_ok','period_cv','step_span_s','fast_short','persistent_toe','excess_flight','hard_landing']}))
            n=len(walks);hits=sum(r['symptom'] is True for r in walks)
            assert all(j[k]==s[k]==st[k]==v for k,v in dict(walking=n,maintained=kept,tracking=tracks,joint=joint,symptom_n=hits).items())
            decision=(n>=16 and not s['unscored'] and hits*10<=n) if stage=='Preserve' else joint>=16
            assert decision==row[stage.lower()]==gate['checks'][stage.lower()]
            stages.append('Pass' if decision else 'Fail')
            rate=f'{hits}/{n}' if n else 'n/a'
            detailed.append(f"| {t} | {stage} | {n} | {s['early']} | {kept} | {rate} | {val(s['mae_m_s'])} | {val(s['response_m_s'])} | {tracks} | {joint} |")
            if stage=='Respond':
                a=sum(r['mae_m_s']<=.15 for r in walks)
                b=sum(r['response_m_s']>=.15 for r in walks)
                diag.append(f'| {t} | {n} | {a} | {b} | {tracks} |')
            for f in dest.iterdir():
                if f.is_file():sha[str(f.relative_to(OUT.parent))]=hashfile(f)
        reason=nextq['tracks'][t]['status']
        slots=[j for j in nextq['jobs'].values() if j['track']==t]
        if not gate['eligible']:
            assert reason=='held' and all(j['status']=='held' and not j.get('pid') for j in slots)
        lines.append(f"| {name} ({row['seed']}) | {stages[0]} | {stages[1]} | {reason.title()} |")
    assert nsteps==40_000_000 and iters==6260 and count==120
    audit=get(OUT/'Termination-audit.json')
    for key in ['Flight-Respond','Toe-Respond']:
        v=audit[key]
        assert v['max_error']<1e-6 and len(v['ends'])==20 and all(r['step']==6 and r['angle_fail'] and not r['z_fail'] for r in v['ends'])
    v=audit['Toe-Preserve']
    assert v['max_error']<1e-6 and len(v['ends'])==6 and all(r['z_fail'] for r in v['ends'])
    for stage in ('Toe-Respond','Flight-Respond'):
        rec=[json.loads(line) for line in (P/stage/'metrics.jsonl').read_text().splitlines()]
        assert all(r['length']<6.1 for r in rec if r['steps']%2000000==0)
    rapid=get(P/'Rapid-Respond'/'score.json')['rows']
    assert all(r['gait'] and not r['symptom'] and r['mae_m_s']<=.15 and r['response_m_s']<.15 for r in rapid)
    flight=get(P/'Flight-Preserve'/'score.json')['rows']
    assert len([r for r in flight if r['full'] and not r['period_ok'] and not r['gait']])==5
    lines+=['',f'{nsteps:,} pilot steps across six fits, {iters:,} PPO iterations and {count} final trials. '
        f"UTC interval {p5['start']} to {p5['ended']}.",
        '', '## Endpoint checks', '',
        '| Case | Test | Walk | Early end | Keep | Target / valid | MAE | Fast − slow | Track | Joint |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',*detailed,'',
        'Walk, Keep, Track and Joint each use all 20 starts. Keep counts valid walks without the target symptom. '
        'MAE and fast minus slow are means in m/s over valid walks only. Track counts valid walks meeting both speed checks. '
        'Joint counts trials passing walking, retention and speed together. A dash or n/a means there were no valid walks to measure.',
        '', '## Speed task on Respond', '',
        '| Case | Walk | MAE ≤ 0.15 | Response ≥ 0.15 | Both |','|---|---:|---:|---:|---:|',*diag,'',
        '## What blocked progression', '',
        '* **Rapid.** All 20 Respond walks met the error test, but none separated the fast and slow blocks by 0.15 m/s. The largest separation was 0.066 m/s. No original rapid-step event was detected in either fit.',
        '* **Toe.** Six Preserve episodes ended at the lower height limit. The remaining 14 walks showed no persistent toe support.',
        '* **Flight.** All 20 Preserve episodes reached eight seconds. Five failed the step-regularity test. Seven of the 15 valid walks had unsupported time above 10%.',
        '* **Toe and Flight under Respond.** All 40 endpoints exceeded the torso angle limit at action six (0.048 seconds), before the first speed change at 2 seconds. No old symptom rate is estimable. Mean training episode length was already about six steps by 2M steps in both fits and remained there at every later 2M checkpoint.',
        '', 'Replaying all 46 early endings in stock Walker2d with saved actions reproduced every termination step. The largest absolute position discrepancy was below 0.000001. [Termination audit](Termination-audit.json)',
        '', 'The pilot used the maximum allowed speed cost (4), applied from the first action while filtered speed starts at zero. This could discourage long episodes during early learning. The pilot tested one coefficient and cannot isolate a cause. The original reward also still favors 1.30 m/s. No extra training was launched.', '',
        '## Interpretation', '',
        'Preserve retained the repaired reward and exposed the speed cue. Its gate requires at least 16 valid walks with at most 10% showing the original target and no missing target measurements among valid walks. Respond added one prespecified speed-error penalty. It requires at least 16 joint successes. '
        'The two tests used disjoint initial-state panels. Other symptoms were descriptive only.','',
        'All three historical pairs first passed a separate recheck. The independent AI reviewer inspected anonymous pose strips and load traces and identified the one early fall already counted in the Rapid archive recheck. There was no human review.','',
        'These results concern the selected policies and one calibration cost. They do not decide whether a language model benefits from seeing the repair history.',
        '', '[Pilot protocol](../Phase5-Fixed/Protocol.md) · [All 120 outcomes](Trials.csv) · [Review record](Review/resolution.json) · [Downstream protocol](Protocol.md)']
    if all(v['status']=='held' for v in nextq['tracks'].values()):
        lines[2:2]=['**No case cleared both pilot checks. All 12 comparison slots were held. No reward-editor calls, Phase 6 fits or Phase 7 recurrence measurements took place.**','']
    with (OUT/'Trials.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(observations[0]));writer.writeheader();writer.writerows(observations)
    (OUT/'Summary.md').write_text('\n'.join(lines)+'\n')
    for f in [P/'manifest.json',P/'results.json',P/'baseline/summary.json',OUT/'manifest.json',OUT/'results.json',OUT/'Trials.csv',OUT/'Summary.md',OUT/'Review/resolution.json',OUT/'Termination-audit.json']:
        sha[str(f.relative_to(OUT.parent))]=hashfile(f)
    (OUT/'checksums.json').write_text(json.dumps(sha,indent=2,sort_keys=True)+'\n')
    print('\n'.join(lines[:28]))
if __name__=='__main__':report()
