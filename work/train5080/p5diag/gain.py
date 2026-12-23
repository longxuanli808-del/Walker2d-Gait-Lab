"""One exploratory input-sensitivity probe only. No changes to models, rewards, gates or fitting."""
from probe import fetch
script="""
from evaluate5 import evaluate
import tempfile
class InputProbe:
    training = False
    norm_reward = False
    def __init__(self,norm):self.norm=norm
    def normalize_obs(self,x):
        y=self.norm.normalize_obs(x)
        center=x.copy()
        center[...,17]=1.30
        # Leave physical state and the nominal input unchanged. Double only
        # the final normalized feature's deviation from nominal, for diagnosis.
        y[...,17]+=y[...,17]-self.norm.normalize_obs(center)[...,17]
        return y
answer={}
for key in ('Rapid-A','Rapid-B','Toe-A','Toe-B'):
    net,norm=loadmodel(key)
    cfg=read(d/key/'config.json')
    scored=read(d/key/'score.json')
    try:
        with tempfile.TemporaryDirectory(dir=l) as td:
            result=evaluate(net,InputProbe(norm),cfg['track'],cfg['eval_starts'],Path(td),commands=True)
            assert [(r['start'],r['initial_hash'],r['order']) for r in result['rows']]==[(r['start'],r['initial_hash'],r['order']) for r in scored['rows']]
            with np.load(Path(td)/'trajectories.npz',allow_pickle=False) as raw, np.load(d/key/'trajectories.npz',allow_pickle=False) as old:
                for r in result['rows']:
                    idx=str(r['start'])
                    assert np.array_equal(old['a'+idx][:250],raw['a'+idx][:250])
                    assert np.array_equal(old['c'+idx][:r['steps']],raw['c'+idx][:len(old['c'+idx])])
                    if r['full']:
                        x=raw['x'+idx]
                        means=[(x[i+250]-x[i])/2 for i in (250,500)]
                        r['slow'],r['fast']=means[::1 if r['order']==0 else -1]
                        assert abs(r['fast']-r['slow']-r['response_m_s'])<1e-8
            answer[key]=result
    finally:
        norm.close()
emit(answer)
"""
if __name__=='__main__':
    import statistics
    D=fetch('DiagnosticOnlyInputGain2',script)
    for k,v in D.items():
        print(k,*[v[a] for a in ['full','walking','maintained','symptom_n','tracking','joint','mae_m_s','response_m_s']])
        for m in ['slow','fast']:
            rows=[r[m] for r in v['rows'] if r['gait']]
            if rows:print(m,statistics.mean(rows))
