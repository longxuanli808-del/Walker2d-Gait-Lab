"""Build a separate exploratory restart. No previous files may be edited."""
import hashlib,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
old=here.parent/'p4e14'
src=here/'src'
out=old/'archive/results/p4e14'
arm='flight0-37401'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_bytes())
def write(f,text):
    if f.suffix=='.py':compile(text,str(f),'exec')
    f.write_text(text,encoding='utf-8')
def between(s,a,b,repl):
    beg=s.index(a);end=s.index(b,beg)
    return s[:beg]+repl+s[end:]
assert not (here/'deploy.log').exists()
frozen=read(out/'locked.json')['files']
for k,digest in frozen.items():
    f=old/'src'/k
    assert sha(f)==digest
    if k not in ('acquire.py','study.json','train.py','batch.py'):shutil.copyfile(f,src/f.name)
ckpt=read(out/arm/'checkpoints.json')[2]
assert ckpt['steps']==6000000
for suffix,field in [('zip','model'),('pkl','norm')]:
    assert sha(old/'archive/checkpoints/p4e14'/arm/('step-6000000.'+suffix))==ckpt[field]
levels=[6000000,6499200,6998400,7497600,8000000,8499200,8998400,9497600,10000000]
spec=dict(study='p4e15',phase='4 only',parent='p4e14',seed=37401,task='Walker2d-v5',resume=6000000,steps=10000000,levels=levels,lr=.0001,original_lr=.0003,
    dev=462000,hold=550000,fresh=560000,preview=406000,
    role='Plan A. An exploratory R0 stability screen. Restore the original 6M checkpoint and reduce the learning rate for 4M additional steps. Leave the reward and task unchanged.',
    design='Retain the original rollout lengths of 50 (25 at each 2M boundary), 128 environments and 10 PPO epochs. Save at the closest full update to each 0.5M. Restart episodes and RNG streams from seed 37401. The 4E.14 comparison did not restart at 6M. Differences cannot be attributed solely to learning rate.',
    gates='Evaluate all 20 development starts at every checkpoint. The primary 10M R0 screen uses the 20 previously observed matched-budget hold starts. At least 16/20 walks and at least 30% of those walks with more than 10% unsupported time. The flight-specific screen permits at most 20%. Strict walking permits at most 10%. All original gait checks apply. A failed walk does not count as a symptom-free walk.',
    decision='Advance to a matched R1 pilot only if R0 meets both criteria on the primary screen at 10M. The additional 20 starts at 560000 are a secondary descriptive check only. Do not select earlier checkpoints. Heel posture and first-second foot separation are diagnostics only.',
    checkpoints={arm:ckpt},configs={arm:sha(out/arm/'config.json')},requirements=sha(old/'archive/requirements-lock.txt'),
    reward_arm='cadence1',reward_sha=sha(src/'gait_reward.py'),source_scores=sha(out/'diagnostics/s37401-flight0-6M.scores.json'))
write(src/'study.json',json.dumps(spec,indent=2)+'\n')
t=(old/'src/acquire.py').read_text()
t=t.replace("{n//1000000}M","{n}").replace("label=tag(seed,g,n)+('-hold' if hold else '')","label=tag(seed,g,n)+('-fresh' if hold=='fresh' else '-hold' if hold else '')")
write(src/'acquire.py',t)
t=(old/'src/train.py').read_text()
t=t.replace("p4e14","p4e15").replace("'step-2000000'","'step-6000000'").replace('first 2M','original 6M')
t=between(t,'    clips=saves','    previews=[]','    clips=saves.copy()\n')
t=t.replace('lr=.0003,target_kl','lr=study["lr"],target_kl')
t=t.replace('row=dict(steps=s,elapsed=', '''rates={float(g['lr']) for g in model.policy.optimizer.param_groups}
        assert rates=={study['lr']} and model.learning_rate==study['lr'] and model.lr_schedule(0.)==study['lr']
        row=dict(steps=s,lr=next(iter(rates)),elapsed=''')
t=t.replace('_n_updates==3130','_n_updates==9390').replace('{78130}','{234390}').replace("steps=2000000,iterations=313,adam_steps=78130","steps=6000000,iterations=939,adam_steps=234390")
t=t.replace('        net.set_random_seed(seed)','''        assert {float(g['lr']) for g in net.policy.optimizer.param_groups}=={study['original_lr']}
        net.learning_rate=study['lr']
        net._setup_lr_schedule()
        for group_state in net.policy.optimizer.param_groups:
            group_state['lr']=study['lr']
        assert net.lr_schedule(1.)==net.lr_schedule(0.)==.0001
        net.set_random_seed(seed)''')
t=t.replace('        x=norm.reset()[0]',"""        assert loaded.learning_rate==loaded.lr_schedule(.4)==study['lr']
        assert {float(g['lr']) for g in loaded.policy.optimizer.param_groups}=={study['lr']}
        x=norm.reset()[0]""")
write(src/'train.py',t)
t=(old/'src/batch.py').read_text().replace('4E.14. Extend only the R0 control. Reuse previously saved R1.','4E.15. Restart the 6M R0 control under Plan A.').replace("p4e14","p4e15").replace("maximum=4","maximum=8")
t=between(t,"    assert parent==","def save(s):",'''    assert parent=='p4e14' and spec['seed']==37401 and levels==[6000000,6499200,6998400,7497600,8000000,8499200,8998400,9497600,10000000]
    assert spec['lr']==.0001 and spec['original_lr']==.0003 and spec['resume']==6000000
    assert sha(root/'requirements-lock.txt')==spec['requirements']
    assert read(old/'queue.json')['status']=='done'
    pr.selftest();detector.selftest();ac.sensors.selftest()
    for f,h in lock.items():
        if f not in ('batch.py','acquire.py','study.json','train.py'):
            assert h==sha(safe(root/'training'/parent/f)),f
    key=keys[0]
    cfg=old/key/'config.json'
    assert sha(safe(cfg))==spec['configs'][key]
    assert sha(safe(old/'diagnostics/s37401-flight0-6M.scores.json'))==spec['source_scores']
    data=read(cfg)
    assert data['seed']==37401 and data['steps']==10000000 and data['lock']==spec['requirements']
    assert read(old/key/'checkpoints.json')[2]==spec['checkpoints'][key]
    path=safe(root/'checkpoints'/parent/key/'step-6000000')
    for ext,c in [('.zip','model'),('.pkl','norm')]:
        assert sha(safe(path.with_suffix(ext)))==spec['checkpoints'][key][c]
    assert data['run']==parent and data['group']=='flight0' and data['files']['gait_reward.py']==lock['gait_reward.py']==spec['reward_sha']
    assert spec['reward_arm']==data['reward_arm']=='cadence1' and data['lr']==.0003 and data['envs']==128
    net=ac.PPO.load(str(path.with_suffix('.zip')),device='cpu')
    assert net.num_timesteps==6000000 and net._n_updates==9390 and isinstance(net.policy,TwinPolicy)
    assert {int(x['step'].item()) for x in net.policy.optimizer.state.values()}=={234390}
    assert net.lr_schedule(1.)==.0003 and net.target_kl is None and net.n_steps==50 and net.batch_size==256 and net.n_epochs==10
    vec=ac.VecNormalize.load(str(path.with_suffix('.pkl')),ac.DummyVecEnv([lambda:gym.make('Walker2d-v5')]))
    assert isinstance(vec.obs_rms,PooledStats) and vec.norm_obs and vec.norm_reward
    print('Verified 6M R0, original reward, normalization, Adam 234390 and PPO 9390.',flush=True)
    vec.close()
    assert psutil.virtual_memory().available>5*2**30 and shutil.disk_usage(root).free>5*2**30
''')
t=t.replace("spec['hold' if hold else 'dev']","spec['fresh' if hold=='fresh' else 'hold' if hold else 'dev']")
t=between(t,'    if not hold and n==2000000:',"    v=pr.label(rows)",'''    if not hold and n==6000000:
        assert rows==read(old/'diagnostics/s37401-flight0-6M.scores.json')['episodes'], '6M replay mismatch'
''')
t=t.replace("R0 started from 2M","Plan A R0 started from 6M")
t=t.replace("    for i,n in [(0,2000000),(0,10000000)]:evaluate(i,n,True)","    evaluate(0,10000000,True)\n    evaluate(0,10000000,'fresh')")
write(src/'batch.py',t)
print('Prepared and checked',len(list(src.iterdir())),'source files.')
