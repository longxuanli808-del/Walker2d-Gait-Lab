from pathlib import Path
m=Path('../p4e20/src/manage.py').read_text().replace('p4e20','p4e21')
m='"""Paired development screen for two independent toe baseline seeds."""\n'+m[m.index('from pathlib'):]
m=m[:m.index('ORDER=')]+"""ORDER=[(840001,'T1'),(842001,'T1')]
TRACK={'T1':'toe'}
"""+m[m.index('def now'):]
m=m[:m.index('    audit=OUT')]+"""    assert shutil.disk_usage(ROOT).free>8*2**30
    ref=read(BASE/'references.json')
    assert set(ref)=={str(s) for s,_ in ORDER}
    prev=ROOT/'training/p4e20'
    assert sha(prev/'compare19.py')==sha(BASE/'compare19.py')
    for name in ('measures.py','stride.py','detector.py','rules.json','heel.py','base_reward.py','sensors.py','bilateral.py'):
        assert sha(BASE/'toe'/name)==sha(prev/'toe'/name),name
    assert sha(BASE/'toe/toe_reward.py')==sha(ROOT/'training/p4e19/toe/toe_reward.py')
    controls={}
    from compare19 import score_panel
    from analyze import DEV
    for seed,pins in ref.items():
        base=ROOT/'results/p4e20'/seed/'T0'
        assert not any(p.is_symlink() or p.is_junction() for p in (base,*base.parents))
        for name,h in pins.items():assert sha(base/name)==h,(seed,name)
        before=read(base/'state.json')
        assert before['status']=='done' and before['steps']==8000000
        cfg=read(base/'config.json')
        assert cfg['seed']==cfg['reset_base']==int(seed) and cfg['eval_starts']==list(DEV)
        score=read(base/'score.json')
        assert sha(base/'trajectories.npz')==score['trace_sha256']
        assert score['checkpoint']==before['checkpoints'][-1]
        assert score['steps']==8000000 and score['seed']==int(seed)
        assert score_panel('Toe',score,DEV,True)['eligible']
        assert score['walking']==score['symptom_n']==20
        controls[seed]=score
    return controls
"""+m[m.index('def submit'):]
m=m[:m.index("    if t=='F1'")]+"""    base=ROOT/'results/p4e20'/str(s)/'T0'
    old=read(base/'state.json')
    for k in ['initial','first_rollout','reset_base']:assert d[k]==old[k],(s,k)
    original=read(base/'config.json')
    for k in ('seed','reset_base','task','lr','workers','envs','steps','cpu','rollout','epochs','batch_size','mlp','eval_starts','policy','lock','versions'):
        assert cfg[k]==original[k],(s,k)
    assert d['restart_weights']==d['checkpoints'][1]['weights']
    assert cfg['reward_sha256']==sha(BASE/'toe/toe_reward.py')
"""+m[m.index('    row.update(ended=now(),status='):]
m=m.replace('Six jobs','Two jobs').replace('parallelism=3,planned_steps=48000000','parallelism=2,planned_steps=16000000').replace('len(active)<3','len(active)<2').replace("len(q['cases'])==6","len(q['cases'])==2").replace(' Anonymous review pending.','')
Path('src/manage.py').write_text(m)
d=Path('../p4e20/deploy.py').read_text().replace('p4e20','p4e21')
d=d[:d.index("        if which=='audit'")]+d[d.index('        raw=f.read_bytes()'):]
d=d.replace("    if which!='audit':","    if which=='check':")
d=d[:d.index("    if which=='audit'")]+'''    script+="""
assert {x.relative_to(b).as_posix() for x in b.rglob('*') if x.is_file()}==set(items)
invoke('manage.py','--check')
invoke('toe/job.py','--check')
'''+d[d.index("print('Windows preflight complete."):];d=d.replace("    else:ship(sys.argv[1])","    elif sys.argv[1:] == ['check']:ship('check')\n    else:raise ValueError('Expected check or launch')")
Path('deploy.py').write_text(d)
