from pathlib import Path
import json,sys,math,hashlib
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
base=Path(__file__).resolve().parent/sys.argv[1]
remote=base/'results/benchmarks/b03'
for name,sha in json.loads((remote/'manifest.json').read_text()).items():
    assert hashlib.sha256((base/name).read_bytes()).hexdigest()==sha
assert (base/'experiments/run_scale_b03.py').read_bytes()==(base.parent/'experiments/run_scale_b03.py').read_bytes()
for path in sorted(remote.glob('*_*.json')):
    ev=EventAccumulator(str(base/'logs/benchmark/b03'/path.stem)).Reload()
    r=json.loads(path.read_text())
    speeds=ev.Scalars('speed/steps_per_second')
    progress=ev.Scalars('progress/percent')
    assert len(speeds)==len(progress)==20
    assert progress[-1].value==100 and progress[-1].step==r['steps']
    assert all(p.step==6400*i and math.isclose(p.value,i*5,abs_tol=1e-5) for i,p in enumerate(progress,1))
    for s,it in zip(speeds,r['iterations']):
        assert s.step==it['steps'] and math.isclose(s.value,it['fps'],rel_tol=0.00001)
    print(path.stem,'OK',len(speeds),'points')
