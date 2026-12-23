"""Assemble the common 4E.24/25 runner with the previously reviewed PPO loop and evaluator."""
from pathlib import Path
import shutil
previous=Path('../p4e22/src')
dst=Path('src')
for src,names in [(previous/'flight','bilateral detector heel measures sample sensors stride base_reward'),(previous/'rapid','gait_reward placement v3'),(previous,'compare19')]:
    for fn in names.split():shutil.copyfile(src/(fn+'.py'), dst/(fn+'.py'))
shutil.copyfile(previous/'flight/rules.json',dst/'rules.json')
for name in ('rapid','toe','flight'):
    fn=name+'_eval.py'
    t=(Path('../p4e23/src')/fn).read_text()
    t=t.replace('in (2000000,4000000)','in (4000000,8000000)').replace("assert stage in (*STAGES, 'source')","assert stage in ('R0','RB','R3')")
    t=t.replace('"""Phase 4E.22 flight validation on held-out paired starts at 8M."""','"""Flight endpoint scoring."""').replace('"""Rapid source and both 4M continuations on the same held-out validation starts."""','"""Rapid endpoint scoring."""')
    (dst/fn).write_text(t)
s=(previous/'flight/vec.py').read_text()
s=s[:s.index("        if arm ==")]+"""        options = {}
        if arm == 'cadence0':
            from gait_reward import Walk
        elif arm == 'cadence3':
            from v3 import Walk
        elif arm in ('exchange','cadence1'):
            from base_reward import Walk
            if arm=='exchange':arm='cadence0'
        elif arm == 'heel2':
            from toe2 import Walk
            options = dict(collected=collected,n_envs=n_envs)
        elif arm in ('flight0','flight1','flight2'):
            from flight2 import Walk
            options = dict(collected=collected,n_envs=n_envs)
        else:
            raise ValueError('Unexpected reward')
"""+s[s.index('        for _ in range(width):'):]
(dst/'vec.py').write_text(s)
s=(previous/'flight/job.py').read_text()
s='"""Common paired PPO trainer for 4E.24 development and 4E.25 validation."""\n'+s[s.index('import hashlib'):]
s=s[:s.index("ROOT =")] + """ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from experiment import SEEDS,ARMS,TRACK,START,STEPS,validate,environment
PHASE=int(sys.argv[1])
RUN='p4e'+str(PHASE)
TOTAL=STEPS[PHASE]
BLOCK=2_000_000
""" + s[s.index('def now()'):]
s=s[:s.index('def verify_inputs')] + """def check():
    import gymnasium as gym, numpy as np, torch
    import detector,measures,heel,sensors,toe2,flight2,placement
    from vec import make_vec
    from sample import TASK
    validate()
    for mod in [detector,measures,heel,sensors,toe2,flight2,placement]:
        mod.selftest()
    reference=None
    for stage,(arm,file) in ARMS.items():
        vec=make_vec(TASK,16,arm,collected=BLOCK)
        try:
            assert vec.seed(54001001)==list(range(54001001,54001017))
            first=vec.reset()
            obs,rewards,dones,_=vec.step(np.zeros((16,6),dtype='f'))
            assert np.isfinite(rewards).all()
            if reference is None:reference=(first,obs,dones)
            assert all(np.array_equal(x,y) for x,y in zip(reference,(first,obs,dones)))
            if stage in ('F0','F1','F2','T2'):assert vec.get_attr('collected')==[BLOCK+16]*16
            print(stage,'worker, dynamics and reset parity passed.',flush=True)
        finally:vec.close()
    print('Preflight passed',flush=True)


""" + s[s.index('def run('):]
s=s.replace('from evaluation import capture, STARTS','''import importlib
    ev=importlib.import_module(TRACK[stage].lower()+'_eval')
    STARTS=ev.STARTS=range(START[PHASE][TRACK[stage]],START[PHASE][TRACK[stage]]+20)
    capture=ev.capture''').replace('from gait_reward import RAMP_STEPS, support_scale','from flight2 import RAMP_STEPS, support_scale')
s=s.replace('arm, reward_file, reward_hash = ARMS[stage]','arm,reward_file=ARMS[stage]\n    reward_hash=sha(HERE/reward_file)').replace("ramped = stage == 'F1'","ramped = stage in ('F1','F2','T2')")
s=s.replace("split='validation'","split='validation' if PHASE==25 else 'development'")
s=s.replace("out, 'flight', seed=406000","out, {'Rapid':'cadence','Toe':'reference','Flight':'flight'}[TRACK[stage]], seed=406000")
s=s.replace("result = capture(net, norm, stage, seed, state['checkpoints'][-1], out)","result = capture(net, norm, stage, seed, state['checkpoints'][-1], out, *([STARTS] if stage.startswith('T') else []))")
s=s.replace('verify_inputs()', 'environment()').replace("if sys.argv[1:] == ['--check']:", "if sys.argv[2:] == ['--check']:")
s=s.replace("stage, raw_seed = sys.argv[1:]","stage, raw_seed = sys.argv[2:]").replace('seed in SEEDS','seed in SEEDS[PHASE][TRACK[stage]]')
s=s.replace("    out, ck = [ROOT", """    lock=json.loads((ROOT/'results'/RUN/'lock.json').read_bytes())
    assert lock['manifest']==sha(HERE/'manifest.json')
    assert f'{seed}-{stage}' in lock['order']
    out, ck = [ROOT""")
(dst/'job.py').write_text(s)
