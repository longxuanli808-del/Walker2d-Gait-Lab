"""Run a locked, held-out diagnostic audit. No fitting or reward changes."""
import sys,os,traceback,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from acquire import here,out,sha,status,capture,now,publish,tag
import detector
def main():
    assert os.environ['USERNAME'].lower()=='local_runner'
    assert json.loads((out.parent/'queue.json').read_bytes())['status']=='done'
    assert json.loads((out/'calibrated.json').read_bytes())['reference_episodes']==40
    detector.selftest()
    spec=out/'fixed.json'
    digests={name:sha(here/name) for name in ['rules.json','study.json','detector.py','audit.py','acquire.py','sensors.py']}
    if not spec.exists():
        with spec.open('x') as h:json.dump(dict(time=now(),files=digests),h)
    assert json.loads(spec.read_bytes())['files']==digests
    aggregates=[]
    for seed in (42,101,302):
        samples=range(91000,91010) if seed==42 else range(96000,96020)
        for n in (2000000,10000000):
            initial=[]
            for g in 'AB':
                key=tag(seed,g,n)
                status('Measuring '+key)
                r=capture(seed,g,n,samples)
                rows=detector.score(r,out/(key+'.npz'))
                initial.append([x['initial_hash'] for x in rows])
                aggregates.append(dict(label=key,train_seed=seed,group=g,steps=n,rows=rows))
                publish(out/(key+'.audit.json'),aggregates[-1])
            assert initial[0]==initial[1]
    publish(out/'events.json',aggregates)
    publish(out/'audit-done.json',dict(time=now(),counts=[len(v['rows']) for v in aggregates],lock=sha(spec),events=sha(out/'events.json')))
    status('Complete. 40 calibration episodes and 160 held-out episodes verified.')
if __name__=='__main__':
 try:main()
 except BaseException as exc:status('Interrupted. '+str(exc)[:140]);traceback.print_exc();sys.exit(1)

