"""Cross-reference all labels, provenance and development quantities cited in the manuscript."""
from pathlib import Path
import csv, json, hashlib, math
from collections import Counter
ROOT=Path(__file__).resolve().parent
def get(path):
    return json.loads((ROOT/path).read_bytes())
def read(path):
    with (ROOT/path).open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def require(test,label):
    if not test: raise ValueError(label)
def digest(data): return hashlib.sha256(data).hexdigest()
def main():
    timings=read('data/throughput.csv')
    require(len(timings)==2 and {r['device'] for r in timings}=={'cpu','cuda'},'Benchmark pair')
    for r in timings:
        require(r['run']=='b03' and r['env']=='Walker2d-v5' and
                [int(r[k]) for k in ('n_envs','workers','steps','warmup','seed')]==[128,8,128000,6400,42],
                'Benchmark configuration')
        rate=int(r['steps'])/float(r['seconds'])
        require(math.isclose(rate,float(r['fps']),abs_tol=0.01) and
                round(rate)=={'cpu':12227,'cuda':5669}[r['device']], 'Appendix B throughput')
    for item in read('evidence/manifest.csv'):
        file=(ROOT/'evidence'/item['file']).resolve()
        require(file.is_relative_to(ROOT/'evidence') and digest(file.read_bytes())==item['sha256'],'Evidence digest mismatch')
    conditions=read('evidence/assignments.csv')
    calls=get('evidence/editor-requests.json')
    records=get('evidence/run-records.json')
    results=get('results.json')
    sources={r['case']+'-'+r['arm']:r for r in read('data/Sources.csv')}
    require(len(calls)==9 and len(records)==len(conditions)==12,'Source count')
    require(set(records)==set(sources)=={a['case']+'-'+a['arm'] for a in conditions},'Assignment keys')
    require(set(calls)=={k for k in records if not k.endswith('-U')},'Editor keys')
    for a in conditions:
        case=a['case']
        arm=a['arm']
        k=case+'-'+arm
        rec=records[k]
        proof=rec['verified']
        require(all(sources[k][n]==a[n] for n in ['policy_sha256','trajectory_sha256','score_sha256']),k+' source')
        require(proof['score_hash']==a['score_sha256'] and proof['trace_sha256']==a['trajectory_sha256'],k+' trace')
        require(rec['training']['steps']==int(a['new_steps']), k+' steps')
        r=results['arms'][k]
        require(proof['walking']==r['valid'] and proof['joint']==r['joint'] and proof['decision']==r['decision'],k+' totals')
        if arm=='U':
            require(float(a['speed_weight'])==float(a['motion_weight'])==0,k+' baseline')
        else:
            call=calls[k]
            require(digest(call['prompt'].encode())==call['prompt_sha256']==a['prompt_sha256'],k+' prompt')
            require(json.loads(call['reply'])==call['edit']=={m:float(a[m]) for m in ['motion_weight','speed_weight']},k+' edit')
            require(call['prompt'].startswith(calls[case+'-C']['prompt']),k+' prefix')
    require(sum(int(a['new_steps']) for a in conditions)==128000000,'Training budget')
    selected=[r for r in read('evidence/development.csv') if int(r['seed']) in (710002,840001,830002)]
    require(len(selected)==3 and all(r['decision']=='passed' and int(r['matched_pairs'])==20 for r in selected),'Selection')
    for r in selected:
        if r['track']=='Flight':
            require([round(float(r[p+'_unsupported_pct']),2) for p in ('control','repair')]==[18.35,.31],'Development flight')
        else:
            require([int(r[p+'_'+r['track'].lower()+'_trials']) for p in ('control','repair')]==[20,0],'Development event counts')
    prior=read('data/development-replication.csv')
    require(Counter(r['track'] for r in prior)==dict(Rapid=3,Toe=3,Flight=3),'Replication design')
    require(Counter(r['track'] for r in prior if r['passed']=='True')==dict(Toe=1,Flight=1),'Replication outcomes')
    require([r['track'] for r in prior if r['skipped']=='True']==['Toe'],'Skipped branch')
    for arm in ['H','F']:
        rows=get('data/scores/Flight-'+arm+'.json')['rows']
        x=[r for r in rows if r['full'] and r['unloaded']>.10]
        require(len(x)==1 and x[0]['start']==66030017 and round(x[0]['unloaded']*100,2)==13.37 and not x[0]['symmetry_ok'] and x[0]['symptom'] is None,'Excluded diagnostic')
    print('Benchmark rates, evidence digests, nine editor choices, twelve assignments, development history and excluded flight example verified.')
if __name__=='__main__':main()
