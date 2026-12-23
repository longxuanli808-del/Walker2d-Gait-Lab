from pathlib import Path
import json,hashlib,shutil
here=Path(__file__).resolve().parent
src=here/'src'; ref=here.parent/'p4e13'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_bytes())
for f in (ref/'src').iterdir():
    if f.suffix in ('.py','.json') and f.name not in ('train.py','batch.py','study.json','gait_reward.py'):shutil.copyfile(f,src/f.name)
r1=ref/'archive/results/p4e13'
r1cfg=read(r1/'flight1-37401/config.json')
s=read(ref/'src/study.json')
r0=here.parent/'p4e6/archive/results/p4e06/flight0-37401'
r0cfg=read(r0/'config.json')
old=here.parent/'p4e3/archive/training/p4e03/gait_reward.py'
assert sha(old)==r0cfg['files']['gait_reward.py'] and r0cfg['group']=='cadence1'
shutil.copyfile(old,src/'gait_reward.py')
s.update(study='p4e14',role='Retrospective matched-budget control. Extend only the original R0 to 10M, keeping its original reward. Compare to archived 4E.13 R1. Single seed 37401. No selection or new optimization on evaluation starts.',
    source='Restore R0 from 4E.06 flight0-37401 at 2M, identical to 4E.03 cadence1-37401. Keep policy, value, optimizer, counters and normalization. Fresh episodes and random streams at 2M as in R1.',
    design='Use the exact 4E.13 20 development starts at each 2M boundary. Compare the original 2M and prespecified 10M endpoints on the same 20 held-out starts as 4E.13. These starts have already been inspected for R1. Do not select a preferred checkpoint. Unassessable walks stay in the denominator. Original models and scoring are frozen.',
    flight='Use the original 4E.03 cadence1 code for flight0, including its base flight cost. R1 also penalizes loss of effective foot support by 0.50. Neither targets toe posture. Require the fault in R0 at equal budget before claiming a 10M repair. Report secondary toe, rapid step and gait outcomes separately.',
    reward_arm='cadence1',reward_sha=sha(old),comparison='p4e13/flight1-37401',comparison_scores=sha(r1/'queue.json'),comparison_config=sha(r1/'flight1-37401/config.json'),comparison_models=read(r1/'flight1-37401/checkpoints.json'))
(src/'study.json').write_text(json.dumps(s,indent=2)+'\n')
code=(ref/'src/train.py').read_text().replace("group=='flight1'","group=='flight0'").replace("name=='p4e13'","name=='p4e14'")
code=code.replace('    resumed=study',"""    # flight0 is the exact original 4E.03 cadence1 reward used for the first 2M.
    reward_name=study['reward_arm']
    assert group=='flight0' and reward_name=='cadence1' and sha(here/'gait_reward.py')==study['reward_sha']
    resumed=study""")
(src/'train.py').write_text(code)
code=(ref/'src/batch.py').read_text()
code='"""Phase 4E.14. Extend only the R0 control. Reuse previously saved R1."""\n'+code[code.index('from pathlib'):]
code=code.replace("maximum=4,keys=keys","maximum=4,keys=keys[:1]").replace("('batch.py','acquire.py','study.json','train.py')","('batch.py','acquire.py','study.json','train.py','gait_reward.py')")
code=code.replace("    for i,key in enumerate(keys):", """    other=safe(root/'results'/'p4e13')
    assert sha(safe(other/'queue.json'))==spec['comparison_scores'] and read(other/'queue.json')['status']=='done'
    assert sha(safe(other/keys[1]/'config.json'))==spec['comparison_config']
    assert read(other/keys[1]/'checkpoints.json')==spec['comparison_models']
    for i,key in enumerate(keys):""")
code=code.replace("        if i:\n            assert data['reward_arm']=='flight1' and data['files']['gait_reward.py']==lock['gait_reward.py']", """        if i==0:
            assert data['run']=='p4e03' and data['group']=='cadence1' and data['files']['gait_reward.py']==lock['gait_reward.py']==spec['reward_sha']
            assert spec['reward_arm']=='cadence1' and data['lr']==.0003 and data['envs']==128""")
code=code.replace('V3 independent, recovered flight1','Original R0 reward and recovered flight0')
code=code[:code.index('def prepare():')]+code[code.index('def evaluate('):]
code=code.replace("assert run=='p4e13'","assert run=='p4e14'").replace("    key=keys[1]","    key=keys[0]").replace("'pilot','flight1','37401'","'pilot','flight0','37401'").replace("note(f'R1 started","note(f'R0 started").replace('    prepare()\n    evaluate(0,2000000)\n','').replace("evaluate(1,n);seen.add(n)","evaluate(0,n);seen.add(n)").replace("[(0,2000000),(1,2000000),(1,10000000)]","[(0,2000000),(0,10000000)]")
code=code.replace("    v=pr.label(rows)", """    if n==2000000:
        assert scores==read(root/'results/p4e13/diagnostics'/(tag+'.scores.json'))
    v=pr.label(rows)""")
(src/'batch.py').write_text(code)
(here/'deploye.py').write_text((ref/'deploye.py').read_text().replace('p4e13','p4e14').replace('Phase4E13','Phase4E14'))
(here/'status14.py').write_text((ref/'status13.py').read_text().replace('flight1-','flight0-'))
for f in src.glob('*.py'):compile(f.read_bytes(),str(f),'exec')
print('R0 reward',sha(old),'R1 reference',s['comparison_config'])
