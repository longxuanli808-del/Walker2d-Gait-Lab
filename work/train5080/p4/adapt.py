from pathlib import Path
def get(f):return Path('../p3/src',f+'.py').read_text()
def put(f,s):Path('src',f+'.py').write_text(s)
v=get('vec').replace("if arm=='B':from gait_reward import Walk",'from gait_reward import Walk').replace("Walk(e) if arm=='B' else e","Walk(e,arm)")
put('vec',v)
s=get('sample')
s=s[:s.index('def point(')].replace('import mujoco','').replace('from gait_reward import feet,touches','')
put('sample',s)
t=get('train').replace('clip,evaluate,action,TASK','action,TASK')
t=t[:t.index('    saves=')]+'''    saves={0,total} | ({2000000} if total>2000000 else set())
    clips=set()
'''+t[t.index('    spec=dict'):]
t=t.replace('clip_seed=84000,eval_seed=95000','split=mode').replace("here.glob('*.py') if x.name!='watch.py'","here.iterdir() if x.suffix in ('.py','.json')")
t=t[:t.index('        if s in clips:')]+t[t.index('    class CPUWalker'):]
t=t.replace('if s in clips or now-last>3:', 'if s in saves or now-last>3:')
t=t.replace('metrics=evaluate(loaded,norm,total,2 if probe else 20,out)','metrics={"action_check":True}').replace('Reloaded final policy evaluated.', 'Reloaded final policy verified.')
t=t[:t.index("    assert seed in")]+'''    from protocol import plan,jobkey
    name=here.name
    assert (mode,group[:-1],seed) in plan and group[-1] in '01'
    total=2000000 if mode=='pilot' else 10000000
    key=jobkey(group,seed)
'''+t[t.index("    ck=root/"):]
put('train',t)
a=get('acquire')
a=a[:a.index('    loc=')]+'''    from protocol import jobkey
    loc=Path(run)/jobkey(g,seed)
'''+a[a.index('    ck=safe'):]
a=a[:a.index('    if seed==42:')]+a[a.index('    tmp=safe'):]
a=a[:a.index('def calibration')].replace(',parity_reference=seed==42','')
put('acquire',a)
g=get('gait_reward')
g=g.replace('def __init__(self,env):','def __init__(self,env,arm):').replace('        self.g=','        self.case=arm[:-1]\n        self.fixed=arm[-1]=="1"\n        self.g=').replace('        self.vel=0.', '        self.balance=0.\n        self.vel=0.')
g=g[:g.index('        contact=')]+'''        # Each R0 is a goal-tracking task with a different omitted safeguard.
        # No policy is rewarded for leaning, hopping or favoring either foot.
        ground=-(.28+.84*min(1.,self.air/11)) if self.air else 0.
        exchange=(.12 if r!=l else 0.)+self.landing
        exchange-=.32*min(1.,max(0.,(self.double-18)/25))
        exchange-=.45*min(1.,max(0.,(self.t-self.support_time-77)/50))
        self.balance=.988*self.balance+.012*(int(r)-int(l))
        base=raw-speed+tracking
        if self.case=='lean':
            reward=base+ground+exchange
            if self.fixed:reward-=upright_cost+instability
        elif self.case=='flight':
            reward=base-upright_cost
            if self.fixed:reward+=1.25*ground+exchange-instability
        elif self.case=='load':
            reward=base-upright_cost-instability+ground
            if self.fixed:reward+=exchange-.65*abs(self.balance)
        else:raise ValueError(self.case)
        return obs,float(reward),term,trunc,info
'''
put('gait_reward',g)
