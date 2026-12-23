from pathlib import Path
import hashlib,json
s=Path('src')
base=Path('../p4e6')
a=base/'archive'
r=a/'results/p4e06'
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_bytes())
def edit(name,*pairs):
    t=(base/name).read_text()
    for k,v in pairs:
        assert k in t,k
        t=t.replace(k,v)
    compile(t,name,'exec')
    Path(name).write_text(t)
for f in ('gait_reward.py','bilateral.py','vec.py','measures.py','stride.py','sensors.py','sample.py','detector.py','rules.json','protocol.py'):
    assert h(base/'src'/f)==h(a/'training/p4e06'/f),f
    (s/f).write_bytes((base/'src'/f).read_bytes())
orig=read(base/'src/study.json')
spec=dict(study='p4e13',phase='4 only',parent='p4e06',seed=37401,task='Walker2d-v5',resume=2000000,steps=10000000,levels=list(range(2000000,10000001,2000000)),dev=462000,hold=550000,preview=406000,
role='One exploratory extension of the failed R1. Continue its unchanged PPO and reward to 10M total, not a new repair. R0 remains the 2M frozen reference. Unequal training budgets do not identify a reward effect. One training seed. No Phase 5.',
source='Both checkpoints are the archived Phase 4E.6 flight pair. R0 was selected retrospectively from 4E.3. Restore R1 policy, value, Adam, counters and normalizers. Reset episodes and randomness at continuation. No bitwise equivalence to uninterrupted training is asserted.',
design='Replay the original 20 development starts at both 2M snapshots and every R1 2M boundary. Only 10M is the extended endpoint. Use a fresh set of 20 starts for all three comparisons of fixed R0, R1 at 2M and R1 at 10M. Score complete trajectories only. Old failures remain in the results. Preview resets are independent.',
flight=orig['flight'],gates=orig['gates'],thresholds='The flight-specific screen uses the original 20% ceiling on unsupported time to permit detection above 10%. Strict walking uses 10%. The unchanged detector uses normal load, not inferred foot height. Inheriting protocol.py preserves the earlier scoring functions. The execution budget and case selection come from this study.',
checkpoints={},configs={},requirements=h(a/'requirements-lock.txt'))
for j in (0,1):
    k=f'flight{j}-37401'
    n=read(r/k/'checkpoints.json')[-1]
    assert n['steps']==2000000
    for ext,key in [('zip','model'),('pkl','norm')]:assert h(a/'checkpoints/p4e06'/k/('step-2000000.'+ext))==n[key]
    spec['checkpoints'][k]=n
    spec['configs'][k]=h(r/k/'config.json')
(s/'study.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n')
edit('src/train.py',('import os,sys','import shutil,os,sys'),('saves=set(range(0,total+1,2000000)) | {512000,1024000}',"""study=json.loads((here/'study.json').read_bytes())
    resumed=study['resume']
    ckpt=study['checkpoints'][key]
    src=root/'checkpoints'/study['parent']/key/'step-2000000'
    modelpath=src.with_suffix('.zip')
    normpath=src.with_suffix('.pkl')
    assert sha(modelpath)==ckpt['model'] and sha(normpath)==ckpt['norm']
    saves=set(study['levels'])"""),
 ('clips=saves | {6400,25600,51200}', 'clips=saves | {resumed+i for i in (6400,25600,51200)}'),('range(0,total,2000000)','range(resumed,total,2000000)'),
 ('spec=dict(run=name,','spec=dict(run=name,source=study["parent"]+"/"+key,checkpoint=ckpt,'),
 ('vec=VecNormalize(make_vec(TASK,128,reward_name),norm_obs=True,norm_reward=True,clip_obs=10.,clip_reward=10.,gamma=.99)\n    vec.obs_rms=PooledStats(shape=(17,))',"""vec=VecNormalize.load(str(normpath),make_vec(TASK,128,reward_name))
    assert isinstance(vec.obs_rms,PooledStats) and vec.norm_reward and vec.norm_obs
    vec.training=True"""),
 ('fps=round(s/max','fps=round((s-resumed)/max'),('if s else None','if s>resumed else None'),('int(s>0)','int(s>resumed)'),('0<s<=64000','0<s-resumed<=64000'),
 ('assert (0<taken<=expected) if s else not taken','assert taken==expected'),
 ("            net.save(str(path)+'.zip')\n            vec.save(str(path)+'.pkl')","""            if s==resumed:
                shutil.copyfile(modelpath,path.with_suffix('.zip'))
                shutil.copyfile(normpath,path.with_suffix('.pkl'))
            else:
                net.save(str(path)+'.zip')
                vec.save(str(path)+'.pkl')"""),
 ('self.num_timesteps<=64000','0<self.num_timesteps-resumed<=64000'),('self.num_timesteps==6400','self.num_timesteps-resumed==6400'),
 ("""net=CPUWalker(TwinPolicy,vec,device='cpu',n_steps=50,batch_size=256,n_epochs=10,learning_rate=.0003,target_kl=target,
                 seed=seed,verbose=0,policy_kwargs=dict(net_arch=dict(pi=[64,64],vf=[64,64])))""","""net=CPUWalker.load(str(modelpath),env=vec,device='cpu',force_reset=True,seed=seed)
        assert isinstance(net.policy,TwinPolicy) and net.num_timesteps==resumed and net._n_updates==3130
        assert net.n_steps==50 and net.batch_size==256 and net.n_epochs==10 and net.lr_schedule(1.)==.0003
        assert {int(x['step'].item()) for x in net.policy.optimizer.state.values()}=={78130}
        net.set_random_seed(seed)"""),
 ('update(0,net)','update(resumed,net)'),('snapshot(net,0)','snapshot(net,resumed)'),
 ('total_timesteps=total,callback','total_timesteps=total-resumed,reset_num_timesteps=False,callback'),
 ('        x=norm.reset()[0]',"""        assert loaded.num_timesteps==10000000 and loaded._n_updates==15650
        assert {int(x['step'].item()) for x in loaded.policy.optimizer.state.values()}=={390650}
        x=norm.reset()[0]"""),
 ('total=budget(mode)',"""assert mode=='pilot' and group=='flight1' and seed==37401 and name=='p4e13'
    total=10000000"""),('steps=0,total=total','steps=2000000,iterations=313,adam_steps=78130,total=total'))
edit('src/acquire.py',('def capture(seed,g,n,starts):','def capture(seed,g,n,starts,hold=False):'),('label=tag(seed,g,n)',"label=tag(seed,g,n)+('-hold' if hold else '')"))
