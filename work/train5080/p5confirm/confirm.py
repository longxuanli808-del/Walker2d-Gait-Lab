"""Single prespecified Rapid follow-up with the archived gain transform and evaluator."""
from pathlib import Path
import hashlib, json, os, sys, time, traceback
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
GAIN=ROOT/'training/p5gain'
DEST=ROOT/'results/p5confirm'
STARTS=list(range(64010000,64010020))
FACTOR=1.25
THRESHOLD=16

def sha(f):
    assert f.is_relative_to(ROOT) and '..' not in f.parts and not any(j.is_symlink() or j.is_junction() for j in (f,*f.parents))
    return hashlib.sha256(f.read_bytes()).hexdigest()

def pinned():
    assert sha(GAIN/'manifest.json')=='8ddcd96e86fe0b3396af384537d9ba7027d61c99b8a8f34c12d88f1e855ae148'
    assert sha(ROOT/'results/p5gain/results.json')=='66e836e54b7b5f9848952f72924f625d35df632aa740af3b0528d0359ef20c02'
    assert sha(ROOT/'results/p67extend/Rapid.gate.json')=='912ece54db8ad066689985d52a159a909a2891970db503c3f969a04ce64f4c6c'
    for d in (HERE,GAIN,ROOT/'training/p5extend'):
        for f,h in json.loads((d/'manifest.json').read_bytes()).items():
            assert sha(d/f)==h
    return sha(HERE/'manifest.json')

assert __debug__ and HERE==Path('./training/p5confirm')
PIN=pinned()
sys.path.insert(0,str(GAIN))
import probe as prev
from manage import now, read, safe
from sample import publish

def run(start):
    meta=prev.check_source()
    ck=meta['checkpoint']
    earlier=read(ROOT/'results/p67extend/Rapid.gate.json')
    assert earlier['reason']=='respond' and all(earlier['checks'][k] for k in ('parity','archive','review','preserve'))
    screen=read(ROOT/'results/p5gain/results.json')
    assert screen['status']=='done' and all(screen['checks'].values()) and screen['model']==ck['model']
    previous=set()
    old_hashes=set()
    for task in ('p5fixed','p5adapt','p5ab','p5focus','p5pair','p5extend','p5gain'):
        for sf in (ROOT/'results'/task).rglob('score.json'):
            doc=read(sf)
            if not isinstance(doc,dict):continue
            for row in doc.get('rows',[]):
                if isinstance(row,dict):
                    previous.add(row.get('start'))
                    old_hashes.add(row.get('initial_hash'))
    assert not previous.intersection(STARTS) and 62010000 in previous
    assert not set(STARTS).intersection(range(54010000,54010020))
    net=prev.PPO.load(str(prev.MODEL.with_suffix('.zip')),device='cpu')
    norm=prev.VecNormalize.load(str(prev.MODEL.with_suffix('.pkl')),prev.DummyVecEnv([lambda:prev.speed_task.wrap(prev.gym.make(prev.TASK),prev.speed_task.U)]))
    try:
        assert net.seed==710002 and net.num_timesteps==6000000
        assert isinstance(norm,prev.CommandNormalize) and norm.command_gain==1.
        norm.training=norm.norm_reward=False
        def verify():
            assert prev.weights(net)==ck['weights'] and prev.stats(norm)==meta['norm_stats_sha256']
            assert prev.adam_count(net)==screen['adam_steps'] and norm.command_gain==1.
        verify()
        result=prev.evaluate(net,prev.Gain(norm,FACTOR),'Rapid',STARTS,DEST,commands=True)
        prev.analyze(DEST,result,{})
        verify()
    finally:
        norm.close()
    assert meta==prev.check_source() and pinned()==PIN
    rows=result['rows']
    assert [r['start'] for r in rows]==STARTS and [r['order'] for r in rows]==[0,1]*10
    hashes={r['initial_hash'] for r in rows}
    assert len(hashes)==20 and not (hashes&old_hashes)
    for r in rows:
        assert r['joint']==bool(r['gait'] and r['symptom'] is False and r['mae_m_s']<=.15 and r['response_m_s']>=.15)
    assert result['joint']==sum(x['joint'] for x in rows)
    metrics={k:result[k] for k in ('walking','maintained','tracking','joint','symptom_n','unscored','mae_m_s','response_m_s','falls','orders','full')}
    report=dict(status='done',seed=710002,track='Rapid',manifest=PIN,source_manifest=prev.PIN,
        checkpoint=ck,gain=FACTOR,starts=STARTS,score_sha256=sha(DEST/'score.json'),trace_sha256=result['trace_sha256'],
        windows_sha256=sha(DEST/'windows.json'),gain_manifest=sha(GAIN/'manifest.json'),parent_gate_sha256=sha(ROOT/'results/p67extend/Rapid.gate.json'),
        checks=dict(weights_frozen=True,statistics_frozen=True,optimizer_steps_unchanged=True,archived_review=True,
                    fresh_starts=True,paired_orders_balanced=True,independently_rescored=True),
        passed=result['joint']>=THRESHOLD,threshold=THRESHOLD,ended=now(),elapsed_s=round(time.monotonic()-start,2),**metrics)
    publish(DEST/'results.json',report)
    print('Rapid confirmation',report['passed'],metrics,flush=True)

if __name__=='__main__':
    assert not any(safe(DEST).iterdir())
    start=time.monotonic()
    prev.torch.set_num_threads(1)
    prev.torch.set_num_interop_threads(1)
    prev.torch.set_grad_enabled(False)
    publish(DEST/'lock.json',dict(manifest=PIN,started=now(),gain=FACTOR,starts=STARTS,threshold=THRESHOLD,seed=710002))
    run(start)
