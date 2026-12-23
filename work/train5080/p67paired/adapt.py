from pathlib import Path
here=Path(__file__).resolve().parent
base=here.parent/'p6v2/src'
def write(name,s):
    compile(s,name,'exec')
    (here/'src'/name).write_text(s)
def change(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
def region(a,b,new):
    change(s[s.index(a):s.index(b,s.index(a)+1)],new)
s=(base/'velocity.py').read_text()
region('    if track not in','    cfg =',"""    if track not in ('Rapid','Toe') or variant != 'Paired':
        raise ValueError('Invalid case')
""")
change('enabled=True, command_gain=1., dynamic_gait=True,',"""enabled=bool(edit['speed_weight']), command_gain=1., dynamic_gait=bool(edit['speed_weight']),""")
change('fast_weight=2., window=25','fast_weight=2., window=25, discount_slope=1.35, discount_cap=.50, discount_after=10_000_000')
change("            t = self.env.t","""            t = self.env.t
            before = self.env.collected
            strength = edit['speed_weight']""")
change("            if track == \"Rapid\":\n                # Require","""            discount = 0.
            if track == "Rapid":
                # Require""")
change('                    penalty = weight * max(0., error)',"""                    penalty = weight * max(0., error)
                    if before >= cfg['discount_after'] and cmd == 1.10 and error > 0.:
                        discount = strength * min(cfg['discount_cap'], cfg['discount_slope']*error) * info['placement_credit']
                info['placement_discount'] = discount""")
change('            info["speed_penalty"] = penalty','            penalty *= strength\n            info["speed_penalty"] = penalty')
change('return obs, reward - penalty,','return obs, reward - penalty - discount,')
write('velocity.py',s)
s=(base/'job.py').read_text().replace('p6v2','p67paired').replace('Phase6-V2','Phase67-Paired')
s=s.replace('TOTAL == 10_000_000','TOTAL == (12_000_000 if track=="Rapid" else 10_000_000)').replace('TOTAL==10_000_000','TOTAL==(12_000_000 if track=="Rapid" else 10_000_000)')
region('    reference=json.loads','    control=json.loads',"""    reference=track+'-V2'
    prior=ROOT/'results'/'p6v2'/reference
""")
change("    assert prior_edit == edit and variant == 'V2'", """    assert variant == 'Paired'
    state.update(discount_sum=0.,discount_hits=0)""")
change("parity_control='p6next/'","parity_control='p6v2/'")
change('restart_at=None','restart_at=10_000_000 if track=="Rapid" else None')
change("                    cmd = info['command_m_s']","""                    cmd = info['command_m_s']
                    cut=info.get('placement_discount',0.)
                    if cut:
                        assert track=='Rapid' and self.num_timesteps>10_000_000 and cmd==1.10
                        assert 0. < cut <= .5*info['placement_credit'] + 1.e-9
                        state['discount_sum']+=cut
                        state['discount_hits']+=1""")
region("                    fields=['initial','common_rollout']","                super().train()", """                    if begin==0:
                        fields=['initial','common_rollout']
                        if edit==prior_edit:fields.append('first_rollout')
                        assert all(state[k]==control[k] for k in fields), 'First rollout mismatch'
                        state['matched_start']=True
                    else:
                        assert state['restart_verified'] and state['discount_hits']==0
""")
change("                    snapshot(self, wrapper, step)","""                    if step <= 10_000_000 or not setting['enabled']:
                        assert state['discount_hits']==0
                    snapshot(self, wrapper, step)""")
region('        try:\n            assert begin == 0 and end == TOTAL','            reset_base = config',"""        def fingerprints(net,wrapper):
            return (weights(net),hashlib.sha256(b''.join(np.asarray(getattr(r,k)).tobytes()
                for r in (wrapper.obs_rms,wrapper.ret_rms) for k in ('mean','var','count'))).hexdigest(),
                hashlib.sha256(b''.join(v.detach().cpu().numpy().tobytes()
                for slot in net.policy.optimizer.state.values() for v in slot.values())).hexdigest())
        try:
            if begin==0:
                net, wrapper = init(CPUWalker, physics, track, seed, lr)
                state['initial'],state['initial_norm'],state['initial_adam_hash']=fingerprints(net,wrapper)
                snapshot(net, wrapper, 0)
            else:
                assert track=='Rapid' and begin==10_000_000 and end==TOTAL
                model_path,norm_path=verified_files(begin)
                wrapper=VecNormalize.load(norm_path,physics)
                assert wrapper.training and wrapper.norm_obs and wrapper.norm_reward and wrapper.gamma==.99
                net=CPUWalker.load(model_path,device='cpu',env=wrapper,force_reset=True)
                assert net.seed==seed and net._last_obs is None and net.n_envs==128
                net.set_random_seed(seed)
                verify_model(net,begin)
                assert fingerprints(net,wrapper)==state['pre_restart']
                state['restart_verified']=True
""")
change('            verify_model(net, end)','''            verify_model(net, end)
            if end<TOTAL:state['pre_restart']=fingerprints(net,wrapper)''')
change('    fit(0,TOTAL)',"""    fit(0,10_000_000)
    if track=='Rapid':
        fit(10_000_000,TOTAL)""")
write('job.py',s)
s=(base/'assess.py').read_text().replace('p6v2','p67paired')
change("== task['total'] == 10_000_000","== task['total'] == (12_000_000 if track=='Rapid' else 10_000_000)")
write('assess.py',s)
s=(base/'manager.py').read_text().replace('p6v2','p67paired').replace('Phase 6 V2 paired development fits and frozen checkpoint evaluation','Phase 6 matched fits with Phase 7 verification and per-direction reporting')
change("    assert PLAN['order']==['Rapid-V2','Toe-V2'] and set(PLAN['jobs'])==set(PLAN['order']) and PLAN['parallelism']==2","""    import re
    from report import finalize
    from speed_task import validate
    assert len(PLAN['jobs'])==len(PLAN['order'])==8 and set(PLAN['jobs'])==set(PLAN['order']) and PLAN['parallelism']==3
    assert [PLAN['jobs'][k]['track'] for k in PLAN['order']]==['Rapid','Toe']*4
    tested=set()""")
region("        assert t in ('Rapid','Toe')","def save(q):","""        assert re.fullmatch('[a-f0-9]{24}',k)
        seed,gain,first,total=(710002,1.25,68010000,12000000) if t=='Rapid' else (840001,2.,68020000,10000000)
        assert j['variant']=='Paired' and j['total']==total and j['seed']==seed and j['gain']==gain
        assert j['starts']==list(range(first,first+20))
        edit=validate(j['edit'])
        prior=ROOT/'results/p6v2'
        assert read(prior/j['control']/'state.json')['status']=='done'
        assert not set(read(prior/'blind'/j['control']/'score.json')['starts']).intersection(j['starts'])
        signature=t,edit['speed_weight'],edit['motion_weight']
        if smoke and signature not in tested:
            check_cues(j,prior)
            tested.add(signature)
    if smoke:print('Checked all eight assignments and',len(tested),'distinct reward configurations',flush=True)

""")
region("    old=read(ROOT/'results/p6next/blind'","    for f in ['joint'", """    assert result['starts']==all_starts and sha(OUT/'blind'/k/'score.json')==result['score_hash']
    assert [x['order'] for x in expected['rows']]==[i%2 for i in range(20)]
""")
change('    active={}\n','''    from report import finalize
    q['reports']={}
    active={}
''')
change('        for k,r in jobs.items():\n            if len(active)',"""        for track in ('Rapid','Toe'):
            ids=[key for key,j in jobs.items() if j['track']==track]
            if track in q['reports'] or not all(jobs[key]['status']=='done' for key in ids):continue
            try:
                states=[read(OUT/key/'state.json') for key in ids]
                for field in ('initial','initial_adam_hash','initial_norm','common_rollout'):
                    assert len({s[field] for s in states})==1,field
                if track=='Rapid':assert all(s['restart_verified'] for s in states)
                assert sha(HERE/'assignment.json')==read(HERE/'manifest.json')['assignment.json']
                assignment=read(HERE/'assignment.json')
                assert sorted(assignment[key] for key in ids)==list('CFHU')
                finalize(OUT,track,jobs,assignment)
                q['reports'][track]='verified'
            except Exception as err:
                traceback.print_exc()
                q['reports'][track]='failed '+repr(err)
        for k,r in jobs.items():
            if len(active)""")
change("if all(x['status']=='done' for x in jobs.values()) else","if all(x['status']=='done' for x in jobs.values()) and q['reports']==dict(Rapid='verified',Toe='verified') else")
write('manager.py',s)
