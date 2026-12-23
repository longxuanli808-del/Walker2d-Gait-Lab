"""Check all saved fit records and regenerate the development tables."""
from pathlib import Path
import csv, json, hashlib, zipfile, sys
from statistics import mean
from datetime import datetime
from audit_report import out,here,write
sys.path.insert(0,str(here/'src'))
from analyze import endpoint
from compare19 import score_panel, BASIC
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(z,k):return json.loads(z.read(k+'.json'))
def main():
    data=zipfile.ZipFile(here/'end.zip')
    old=zipfile.ZipFile(here.parent/'p4e19/Verified-Results.zip')
    audit=zipfile.ZipFile(here/'audit.zip')
    controls=read(audit,'controls')
    q=read(data,'results')
    assert q==read(data,'queue')
    assert q['manifest']==sha(here/'src/manifest.json')
    for k,h in json.loads((here/'src/manifest.json').read_bytes())['files'].items():
        assert sha(here/'src'/k)==h,k
    assert q['status']=='done' and len(q['jobs'])==6 and q['actual_steps']==q['planned_steps']==48_000_000
    assert len(q['cases'])==6
    config_fields='task cpu workers envs steps rollout last_of_each_2M epochs batch_size lr target_kl policy feature_stats mlp gamma gae_lambda norm_obs norm_rew device restart_at save lock versions'.split()
    trials=[];toe=[];flight=[];fits=[];direct=[];gait=[]
    for name,job in sorted(q['jobs'].items()):
        t=job['stage']
        s=str(job['seed'])
        prefix=s+'/'+t+'/'
        fetch=lambda key:read(data,prefix+key)
        state,config,score,meta,cp,summary=map(fetch,['state','config','score','trajectories','checkpoints','summary'])
        prev='results/p4e19/'+(prefix if t=='F1' else '820001/T0/')
        orig=read(old,prev+'config')
        assert config['seed']==int(s)
        for k in config_fields:assert config[k]==orig[k],(name,k,config[k],orig[k])
        assert config['reward_sha256']==sha(here/'src'/('flight' if t=='F1' else 'toe')/config['reward_file'])
        assert cp==state['checkpoints']
        assert cp[-1]==meta['checkpoint']==score['checkpoint']
        assert meta['sha256']==score['trace_sha256']==summary['trace_sha256']
        assert state['initial']==cp[0]['weights']
        assert state['restart_weights']==cp[1]['weights']
        assert [a['steps'] for a in cp]==list(range(0,8000001,2000000))
        assert state['steps']==meta['steps']==score['steps']==8000000 and state['iterations']==1252
        assert state['status']==job['status']=='done' and summary['reloaded']
        metrics=[json.loads(line) for line in data.read(prefix+'metrics.jsonl').splitlines()]
        assert len(metrics)==1252
        steps=adam=0
        for j,row in enumerate(metrics,1):
            partial=j%313==0
            steps+=3200 if partial else 6400
            adam+=130 if partial else 250
            assert row['steps']==steps and row['iterations']==j and row['adam_steps']==adam
            if t=='F1':
                assert row['support_scale']==min(1.,steps/2e6)
                assert row['last_step_support_scale']==min(1.,(steps-128)/2e6)
        assert adam==312520 and steps==8000000
        fits.append(dict(seed=s,arm=t,steps=steps,iterations=len(metrics),adam_updates=adam,
                     available_min_GiB=min(k['availableGiB'] for k in metrics),
                     initial_weights=state['initial'],model=cp[-1]['model'],normalization=cp[-1]['norm'],
                     trajectory=meta['sha256'],elapsed_s=state['elapsed']))
        decision=endpoint(t,int(s),score,controls)
        assert decision==read(data,s+'/decision')==q['cases'][name],name
        def save_trials(rows,arm):
            passed=[r for r in rows if all(r[k] for k in BASIC)]
            flight_task=arm!='toe_control'
            expected=[r for r in passed if not flight_task or r['unloaded']<=.20]
            assert [r['start'] for r in expected]==[r['start'] for r in rows if r['gait']]
            gait.append(dict(seed=s,arm=arm,trials=len(rows),completed=sum(r['full'] for r in rows),
                basic_walks=len(passed),target_eligible=len(expected),
                failed_checks=' | '.join(f'{k}={n}' for k in BASIC[1:]
                    if (n:=sum(r['full'] and not r[k] for r in rows)))))
            for r in rows:
                trial=dict(seed=s,arm=arm,basic_walk=all(r[k] for k in BASIC))
                for k in ('start','initial_hash','full','seconds','gait','post_speed','unloaded','step_hz','placement_m',
                          'fast_short','persistent_toe','hard_landing','heel_cm','no_lower','step_asym','tilt_deg','minor',
                          'forward_share_r','forward_share_l','strikes_r','strikes_l','period_ok','symmetry_ok'):
                    trial[k]=r.get(k)
                trials.append(trial)
        if t=='T0':
            assert config['reward_sha256']==orig['reward_sha256']
            assert config['eval_starts']==list(range(1840000,1840020))
            assert score['timeline']==fetch('timeline')
            assert len(score['timeline'])==4
            for step,entry in zip(range(2000000,8000001,2000000),score['timeline']):
                p=score if step==8000000 else fetch('dev-'+str(step)+'/score')
                score_panel('Toe',p,range(1840000,1840020),True)
                assert all(p[k]==v for k,v in entry.items())
                assert p['steps']==step
                assert p['eligible']==(p['walking']>=16 and p['unscored']==0 and 10*p['symptom_n']>=3*p['walking'])
                toe.append(dict(seed=s,**entry,fast_short=p['fast_short_n']))
            save_trials(score['rows'],'toe_control')
        else:
            assert config['eval_starts']==orig['eval_starts']
            assert config['reset_base']==orig['reset_base']
            original=read(old,prev+'state')
            for k in ['initial','common_rollout']:assert state[k]==original[k]
            assert state['first_rollout']!=original['first_rollout']
            ref=controls[s]['F0'];fixed=controls[s]['F1']
            for role,panel in [('reference',ref),('fixed',fixed),('ramp',score)]:save_trials(panel['rows'],role)
            for role,group in [('fixed',fixed),('ramp',score)]:
                x=decision[role];m=x['measures']
                flight.append(dict(seed=s,method=role,valid_F0=x['walks'][0],valid_F1=x['walks'][1],strict_F1=x['strict'][1],
                    completed_F1=sum(bool(r['full']) for r in group['rows']),
                    matches=x['matched'],over10_F0=x['hits'][0],over10_F1=x['hits'][1],
                    fraction_F0=m['unloaded'][0],fraction_F1=m['unloaded'][1],
                    drop_pp=m['drop_pp'],relative_drop=m['relative_drop'],
                    rapid_F1=m['fast_short'][1],toe_F1=m['persistent_toe'][1],decision=x['status']))
            direct.append(dict(seed=s,n_common=len(decision['three_way_starts']),**decision['three_way_fraction']))
        print(name,decision['result'])
    assert len(set(r['initial_weights'] for r in fits))==6
    assert len(trials)==240
    for key,tab in [('Toe-screen',toe),('Flight-screen',flight),('Matched-flight',direct),('Training-checks',fits),('Development-trials',trials),('Gait-checks',gait)]:
        write(key+'.csv',tab)
    (out/'Queue.json').write_bytes(data.read('results.json'))
    elapsed=datetime.fromisoformat(q['ended'])-datetime.fromisoformat(q['start'])
    print('Verified',elapsed,q['min_free_ram_gib'])
if __name__=='__main__':main()
