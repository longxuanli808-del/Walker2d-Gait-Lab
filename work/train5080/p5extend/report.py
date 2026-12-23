"""Export the prespecified repeated checks and pairing information after review."""
from datetime import datetime
from statistics import mean
import csv
from link5 import out, here, json, hashlib


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def speed(v):
    return '—' if v is None else f'{v:.4f}'


def save(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def generate():
    q=read(out/'results.json')
    assert q['verified_steps']==q['planned_steps']==24000000 and q['status']=='done'
    assert q['manifest']==digest(out/'manifest.json')
    assert q['baseline_sha256']==digest(out.parent/'Phase5-Pair/results.json')
    for nm,h in read(out/'manifest.json').items():
        assert digest(here/'src'/nm)==h
    elapsed=datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])
    rows, stats, notes, decisions, lines = [], [], [], [], []
    for t,seed,base in [('Rapid',710002,62010000),('Toe',840001,62020000)]:
        g=read(out.parent/'Phase67-Extend'/(t+'.gate.json'))
        assert g['pilot']==q['manifest'] and g['assessment_steps']==6000000
        assert all(g['checks'][k] for k in ('archive','review','parity','preserve'))
        selected, panels, starts, replicas=[], {}, [], []
        for arm in ('Control','Variant'):
            key=t+'-'+arm
            folder=out/key
            state=read(folder/'state.json')
            assert state['steps']==6000000 and state['status']=='done'
            assert state['seed']==seed and state['adam_steps']==state['initial_adam']+234390
            cfg=read(folder/'config.json')
            assert cfg['command_gain']==1 and cfg['eval_command_gain']==(2 if key=='Toe-Variant' else 1)
            for n in (2,4,6):
                step=n*1000000
                d=folder if n==6 else folder/('eval-'+str(step))
                assert digest(d/'score.json')==g['assessments'][arm][str(step)]
                sm=read(d/'summary.json')
                sc=read(d/'score.json')
                assert sm['trace_sha256']==sc['trace_sha256'] and sm['independently_rescored']
                panel=sc['rows']
                assert [r['start'] for r in panel]==list(range(base,base+20))
                assert [r['order'] for r in panel]==[0,1]*10
                starts.append([r['initial_hash'] for r in panel])
                if t=='Toe':
                    replicas.append((sm['checkpoint']['weights'],sm['norm_stats_sha256'],sm['neutral_sha256']))
                for r in panel:
                    assert r['joint']==bool(r['gait'] and r['symptom'] is False and r['mae_m_s']<=.15 and r['response_m_s']>=.15)
                    rows.append(dict(case=t,seed=seed,arm=arm,added_steps=step,
                        **{k:r[k] for k in ('start','order','steps','gait','symptom','maintained','mae_m_s','response_m_s','tracking','joint')}))
                counts={k:sum(r[k] for r in panel) for k in ('gait','maintained','tracking','joint')}
                counts['walking']=counts.pop('gait')
                assert all(sm[k]==sc[k]==v for k,v in counts.items())
                good=[r for r in panel if r['gait']]
                mal=sum(r['mae_m_s']>.15 for r in good)
                low=sum(r['response_m_s']<.15 for r in good)
                stats.append(dict(case=t,seed=seed,arm=arm,added_steps=step,decisive=n==6,
                    **counts,mae_m_s=sc['mae_m_s'],gap_m_s=sc['response_m_s'],miss_mae=mal,miss_gap=low))
                panels[arm,n]=panel
                if n==6:
                    if counts['joint']>=16:
                        selected.append(arm)
                    notes.append(f"- **{t} {arm}** produced {len(good)} valid walks in 20 trials. Of these, {len(good)-counts['maintained']} lacked a confirmed repair, {mal} missed the error limit and {low} missed the speed gap.")
            series=[sum(r['joint'] for r in panels[arm,n]) for n in (2,4,6)]
            lines.append(f"| {t} | {arm} | {series[0]} | {series[1]} | **{series[2]}** | {sm['walking']} | {sm['maintained']} | {sm['tracking']} | {speed(sm['mae_m_s'])} | {speed(sm['response_m_s'])} |")
        assert all(s==starts[0] for s in starts)
        if t=='Toe':
            assert replicas[:3]==replicas[3:]
        assert g['passed_arms']==selected and g['eligible']==bool(selected)==q['cases'][t]['passed']
        decisions.append(f"- **{t}** (seed {seed}) " + ('qualified via '+', '.join(selected)+'.' if selected else 'held at Phase 5.'))
        gaps=[v['response_m_s']-c['response_m_s'] for c,v in zip(panels['Control',6],panels['Variant',6]) if c['gait'] and v['gait']]
        if gaps:
            notes.append(f"- On {len(gaps)} paired valid starts, the {t} variant changed the mean speed gap by {mean(gaps):+.4f} m/s versus control.")
    assert len(rows)==240 and len(stats)==12
    text=['# Walker2d | Extended command tracking checks','',*decisions,'',
          f'Four concurrent CPU fits took {elapsed}. Each continued its assigned checkpoint for 6 million more transitions. All counts refer to the same 20 starts per direction. The first two checkpoints are diagnostic. Only the last determines eligibility.','',
          '| Case | Arm | Joint at +2M | Joint at +4M | Joint at +6M | Walks | Kept | Tracking | MAE | Speed gap |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',*lines,'',
          'Walks, repair retention, tracking and speed statistics refer to the final checkpoint. Speeds are in m/s and averaged over valid walks. A joint success requires valid walking, the target repair, MAE ≤ 0.15 and fast minus slow speed ≥ 0.15 on the same trial. One arm must reach 16 of 20. All decisions use unrounded values.','',
          '## Final checkpoint diagnostics','',*notes,'','Miss counts can overlap. Each direction has one selected training seed. Rapid continued two different rewards. The two Toe fits agreed on policy weights, normalization statistics and neutral prefixes. The Toe variant doubled command deviation only at evaluation. Previous runs used a different panel of starts, so compare checkpoints within this run when interpreting the effect of longer training.','',
          '[Checkpoint table](Checkpoints.csv) · [Paired trials](Trials.csv) · [Protocol](Protocol.md)','']
    save(out/'Trials.csv',rows)
    save(out/'Checkpoints.csv',stats)
    (out/'Summary.md').write_text('\n'.join(text),encoding='utf8')
    print('\n'.join(text[:21]))


if __name__=='__main__':
    generate()
