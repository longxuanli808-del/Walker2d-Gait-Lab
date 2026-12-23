from pathlib import Path
import json, hashlib
origin=Path('../p4e10/archive/results/p4e10/heel1-47401')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
dest=Path('../../../outputs/Train5080/Phase4E11')
study=json.loads(Path('../p4e10/src/study.json').read_bytes())
del study['resume']
study.update(study='p4e11',source='p4e10/heel1-47401',checkpoint=json.loads((origin/'checkpoints.json').read_bytes())[-1],config_sha=sha(origin/'config.json'),
    steps=18000000,levels=[12000000,14000000,16000000,18000000],
    design='Phase 4 only. Branch twice from the same H +10M policy (relative to C at 8M), Adam state and observation and return statistics. Add 8M steps per arm. Fresh episode and RNG streams with the same seed 47401. CPU PPO, 128 environments, 50-step rollouts (25 at each 2M boundary), batch 256, 10 epochs, Adam at 0.000075. Only the loaded heel reward differs. This tests refinement of H with one training seed.',
    intervention='heel0 retains the exact H reward. heel1 replaces only its loaded foot term with V3. Four fixed 2M blocks use heel targets 11, 8, 5, 2 cm and torso root ceilings 1.275, 1.245, 1.215, 1.185 m. No action overrides, model edits, physics changes or altered gait tests. Read the final substep pose and force at the same instant. The full V3 package is the intervention. Components are not identified separately.',
    assessment='Development starts 481000–481019 at shared +10M and at +12M, +14M, +16M, +18M per arm. Verify source >=16 walks and >=30% persistent toe before training. Preview 483000. Primary comparison at +18M on 20 fresh matched held-out starts 530000–530019 for H at +10M, H and V3 at +18M. No early checkpoint selection. Terminations and non-walks excluded from symptom rates and counted as walking failures.',
    formula='For foot load >=0.05 BW let h=rear clearance (m), z=torso root height, m=max(h,current preceding height on same loaded foot). E(x,t,w)=exp(-max(0,x-t)/w). V3 = 1.2 clip01((.17-h)/.15) + 1.3 E(h,heel_target,.036) + 1.2 E(z,root_ceiling,.045) + 1.3 E(m,heel_target,.018) + I(m<=.02). Both terms using m are zero on the first loaded sample. Multiply by clip01(smoothed velocity/1.3) and clip01((44-loaded_ticks)/16), average over loaded feet or zero if none. Range [0,6]. H retains the 4E.10 formula and its original age taper. Per-environment curriculum clock persists across resets.',
    prev_heel_sha=sha(Path('../p4e10/src/gait_reward.py')),v3_sha=sha(Path('src/gait_reward.py')))
assert study['checkpoint']['steps']==10000000
assert sha(Path('src/reference.py'))==study['reward_sha']
for p in (Path('src/study.json'),dest/'Protocol.json'):p.write_text(json.dumps(study,ensure_ascii=False,indent=2)+'\n')
def change(name,changes):
 p=Path('src')/name
 t=(Path('../p4e10/src')/name).read_text()
 for old,new in changes:
    assert old in t,old
    t=t.replace(old,new)
 compile(t,name,'exec')
 p.write_text(t)
change('protocol.py',[('4E.10','4E.11'),('return 10000000','return 18000000')])
change('acquire.py',[('if n==0:','if n==10000000:')])
change('train.py',[
    ("resume=study['resume'][group]","resume=study"),("resumed==2000000 and total==10000000 and resume['source']=='p4e09/'+key","resumed==10000000 and total==18000000 and resume['source']=='p4e10/heel1-47401'"),
    ("net._n_updates==15650","net._n_updates==28170"),("=={390650}","=={703170}"),("==12520+15650","==12520+28170"),("=={312520+390650}","=={312520+703170}"),
    ("steps=2000000,iterations=313,adam_steps=78130","steps=10000000,iterations=1565,adam_steps=390650"),
    ("    class Watch(BaseCallback):","    trace=[]\n    class Watch(BaseCallback):"),
    ("            lens[:]+=1","""            notes=[x['foot_trace'] for x in self.locals['infos']]
            assert all(x[0]==(self.num_timesteps-resumed)//128 for x in notes)
            trace.extend(notes)
            lens[:]+=1"""),
    ("        rewards.clear()","""        if trace:
            a=np.array(trace)
            assert len(trace)==s-prev
            row.update(phase_index=int((prev-resumed)//2000000+1),load_count=int(a[:,1].sum()),
              stage_count=int(a[:,2].sum()),two_cm_count=int(a[:,3].sum()),
              heel_reward=float(a[:,4].mean()),root_z=float(a[:,5].mean()))
            trace.clear()
        rewards.clear()"""),
    ("if self.num_timesteps-resumed==6400:st['first_rollout']=st['rollout_hash']","""if self.num_timesteps-resumed==6400:
                    st['first_rollout']=st['rollout_hash']
                    st['common_rollout']=hashlib.sha256(b''.join(getattr(rb,k).tobytes() for k in
                       ('observations','actions','episode_starts','values'))).hexdigest()""")])
t=Path('../p4e10/src/batch.py').read_text().split("    assert read(root/'results/p4e09")[1].split('def note(msg):')[0]
change('batch.py',[
    ("    assert read(root/'results/p4e09"+t,"""    assert orig['reward_arm']=='heel1' and orig['lr']==spec['lr']
    assert orig['files']['gait_reward.py']==spec['prev_heel_sha'] and lock['gait_reward.py']==spec['v3_sha']
    assert spec['checkpoint']==read(origin/'checkpoints.json')[-1] and spec['checkpoint']['steps']==10000000
    assert spec['levels']==[12000000,14000000,16000000,18000000]
    for f in ['reference.py','sample.py','heel.py']:
        assert orig['files'][f]==lock[f],f
    import gait_reward
    gait_reward.selftest()
"""),
    ("'step-8000000'","'step-10000000'"),("arms=['U','H']","arms=['H','V3']"),
    ('if len(held)==5','if len(held)==3'),
    ("    who=arms[i] if n else 'Source'","    initial=n==10000000\n    who='Source' if initial else arms[i]"),
    ("    if n:\n        cfg=","    if not initial:\n        cfg="),
    ("spec['resume'][g]['source']","spec['source']"),("spec['resume'][g]['checkpoint']","spec['checkpoint']"),
    ('range(510000,510020)','range(530000,530020)'),
    ("held['source' if not n else ('resume' if n==2000000 else 'R')+str(i)]","held['source' if initial else 'R'+str(i)]"),
    ("elif not n:history[0]=dict(steps=0","elif initial:history[n]=dict(steps=n"),
    ("run=='p4e10'","run=='p4e11'"),('evaluate(0,0)','evaluate(0,10000000)'),('for n in [2000000,*levels]:','for n in levels:'),
    ("s['steps']==10000000 and s['adam_steps']==390650","s['steps']==18000000 and s['adam_steps']==703170"),
    ('completed +10M','completed +18M'),('len(touched)!=10','len(touched)!=8'),
    ("for k in keys})==2","for k in keys})==1\n    assert len({read(out/k/'state.json')['common_rollout'] for k in keys})==1"),
    ("zero==spec['resume'][case+str(i)]['checkpoint']","zero==spec['checkpoint']"),
    ("    evaluate(0,0,True)\n    for n in [2000000,levels[-1]]:\n        for i in [0,1]:evaluate(i,n,True)","    evaluate(0,10000000,True)\n    for i in [0,1]:evaluate(i,levels[-1],True)")])
