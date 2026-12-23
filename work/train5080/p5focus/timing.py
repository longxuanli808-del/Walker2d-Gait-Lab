"""Frozen command response from identical states. No reward edits or optimization."""
from diagnose import collect
from statistics import mean
body="""
result={}
for key in ('Rapid-Control','Rapid-Variant','Toe-Control','Toe-Variant'):
    net,norm,_=loadmodel(key,2000000)
    trials=read(d/key/'score.json')['rows']
    rows=[]
    def act(obs,cmd):
        x=norm.normalize_obs(np.append(obs,cmd))
        return np.clip(net.policy.get_distribution(torch.as_tensor(x[None])).get_actions(deterministic=True).numpy()[0],-1,1)
    with gym.make(TASK) as env, np.load(d/key/'trajectories.npz',allow_pickle=False) as rec:
        for row in trials:
            seed=row['start']; cond=[]
            for cmd in (1.10,1.50):
                obs,_=env.reset(seed=seed)
                assert hashlib.sha256(env.unwrapped.data.qpos.tobytes()+env.unwrapped.data.qvel.tobytes()).hexdigest()==row['initial_hash']
                x=[float(env.unwrapped.data.qpos[0])]; at=None
                old=rec['a'+str(seed)]
                for t in range(1000):
                    if t==250:
                        at=hashlib.sha256(obs.tobytes()).hexdigest()
                    goal=1.30 if t<250 else cmd
                    a=act(obs,goal)
                    if t<250:assert np.array_equal(a,old[t])
                    if not t%125:assert np.array_equal(a,net.predict(norm.normalize_obs(np.append(obs,goal)),deterministic=True)[0])
                    obs,_,term,trunc,_=env.step(a)
                    x.append(float(env.unwrapped.data.qpos[0]))
                    if term or trunc:break
                cond.append(dict(cmd=cmd,full=bool(trunc and not term and t==999),switch=at,
                    v=[(x[i+250]-x[i])/2 for i in range(250,len(x)-250,250)]))
            assert cond[0]['switch']==cond[1]['switch']
            gaps=[b-a for a,b in zip(cond[0]['v'],cond[1]['v'])]
            rows.append(dict(start=seed,conditions=cond,gaps=gaps))
    norm.close()
    result[key]=rows
"""
if __name__=='__main__':
    data=collect('Held',body)
    for k,rows in data.items():
        ok=[r['gaps'] for r in rows if all(x['full'] for x in r['conditions'])]
        print(k,len(ok),[round(mean(v),5) for v in zip(*ok)])
