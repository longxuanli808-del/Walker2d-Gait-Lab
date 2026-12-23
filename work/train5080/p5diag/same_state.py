"""Measure sensitivity to a command change on identical archived states."""
from probe import fetch
script="""
res={}
for key in ['Rapid-A','Rapid-B','Toe-A','Toe-B','Flight-B']:
    f=d/key
    s=read(f/'score.json')
    assert sha(f/'trajectories.npz')==s['trace_sha256']
    X=[]; U=[]; gates=[]; starts=[]
    with np.load(f/'trajectories.npz',allow_pickle=False) as raw:
        for row in s['rows']:
            if not row['gait']:continue
            idx=str(row['start']);starts.append(idx)
            cmd=raw['c'+idx];pos=raw['p'+idx];vel=raw['v'+idx]
            obs=np.concatenate((pos[:-1,1:],np.clip(vel[:-1],-10,10),cmd[:,None]),axis=1)
            assert obs.shape==(1000,18)
            X.append(obs[125::5]); U.append(raw['a'+idx][125::5])
            root=raw['x'+idx];speed=np.diff(root)*125
            low_pass=np.zeros(1001)
            for j,v in enumerate(speed):
                low_pass[j+1]=low_pass[j]*.90+.10*v
            slow=low_pass[1:][cmd==1.1]
            orig=np.clip(slow/1.3,0,1);new=np.clip(slow/1.1,0,1)
            gates.append(dict(start=idx,active_fraction=float(np.mean((slow>0)&(slow<1.30))),
                    mean_progress_change=float(np.mean(new-orig)),original_mean=float(np.mean(orig)),modified_mean=float(np.mean(new))))
    obs=np.concatenate(X);observed=np.concatenate(U)
    def prediction(condition):
        inp=obs.copy()
        if condition:inp[:,-1]=condition
        x=norm.normalize_obs(inp)
        mu=net.policy.get_distribution(torch.as_tensor(x)).get_actions(deterministic=True).numpy()
        return mu,np.clip(mu,-1.,1.)
    states=[]
    for step in [0,505600,1004800,1504000,2000000]:
        net,norm=loadmodel(key,step)
        try:
            a,x=prediction(1.1); z,y=prediction(1.5);m,actual=prediction(None)
            std=net.policy.log_std.exp().mean().item()
            mxerr=float(abs(actual-observed).max()) if step==2000000 else None
            if mxerr is not None: assert mxerr<.0001,(key,mxerr)
            states.append(dict(step=step,raw_rms=float(np.sqrt(np.mean((a-z)**2))),action_rms=float(np.sqrt(np.mean((x-y)**2))),
                     mean_std=std,action_clip_fraction=float(np.mean(abs(m)>=1)),same_action_max_error=mxerr))
        finally:norm.close()
    res[key]=dict(starts=starts,n_states=len(obs),checkpoints=states,progress=gates)
emit(res)
"""
if __name__=='__main__':
    import statistics
    d=fetch('SameState',script)
    for k,r in d.items():
        print(k,r['n_states'],[round(a['action_rms'],4) for a in r['checkpoints']],r['checkpoints'][-1],*[round(statistics.mean(x[f] for x in r['progress']),5) for f in ['active_fraction','mean_progress_change']])
