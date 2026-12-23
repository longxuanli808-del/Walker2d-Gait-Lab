"""Compare deterministic command sensitivity on the same physical states within each case."""
from diagnose import collect
from statistics import mean
code="""
result={}
for track in ('Rapid','Toe'):
    control,variant=[track+'-'+k for k in ('Control','Variant')]
    scores=[read(d/key/'score.json') for key in (control,variant)]
    starts=sorted(set.intersection(*[{r['start'] for r in score['rows'] if r['gait']} for score in scores]))
    X=[]; U=[]
    assert sha(d/control/'trajectories.npz')==scores[0]['trace_sha256']
    with np.load(d/control/'trajectories.npz',allow_pickle=False) as raw:
        for start in starts:
            idx=str(start)
            cmd=raw['c'+idx];pos=raw['p'+idx];vel=raw['v'+idx]
            obs=np.concatenate((pos[:-1,1:],np.clip(vel[:-1],-10,10),cmd[:,None]),axis=1)
            assert obs.shape==(1000,18)
            X.append(obs[125::5]); U.append(raw['a'+idx][125::5])
    obs=np.concatenate(X);stored=np.concatenate(U)
    def predict(cond):
        inp=obs.copy()
        if cond:inp[:,-1]=cond
        y=norm.normalize_obs(inp)
        raw=net.policy.get_distribution(torch.as_tensor(y)).get_actions(deterministic=True).numpy()
        return np.clip(raw,-1,1)
    records=[]
    for key in (control,variant):
        for step in (0,505600,1004800,1504000,2000000):
            net,norm,ref=loadmodel(key,step)
            try:
                gains={}
                for gain in (1,2):
                    norm.command_gain=float(gain)
                    low,high=predict(1.10),predict(1.50)
                    if key==control and step==2000000 and gain==1:
                        err=float(abs(predict(None)-stored).max())
                        assert err<1e-4,err
                    gains[gain]=float(np.sqrt(np.mean((high-low)**2)))
                w=net.policy.mlp_extractor.policy_net[0].weight.detach().numpy()[:,17]
                records.append(dict(key=key,step=step,action_rms=gains,command_weights_l2=float(np.linalg.norm(w)),obs_sd=float(np.sqrt(norm.obs_rms.var[17]+norm.epsilon))))
            finally:norm.close()
    result[track]=dict(starts=starts,states=len(obs),action_error=err,records=records)
"""
if __name__=='__main__':
    for t,info in collect('ActionResponse',code).items():
        print(t,info['states'],info['action_error'])
        for r in info['records']:
            print(r['key'],r['step'],*(round(i,5) for i in [*r['action_rms'].values(),r['command_weights_l2'],r['obs_sd']]))
