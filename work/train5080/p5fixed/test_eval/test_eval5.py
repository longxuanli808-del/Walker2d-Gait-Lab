"""Offline tests of the Phase 5 evaluator using previously archived motion."""
import json
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / 'src'))
import evaluate5 as e
from speed_task import STEPS, HZ, target, score

FILE = BASE.parents[1]/'p4e14/archive/results/p4e14/diagnostics/s37401-flight0-8M.npz'
META = json.loads(FILE.with_suffix('.json').read_bytes())
STARTS = META['starts']


class TraceReplay:
    """A minimal Gym interface that returns recorded poses without physics updates."""
    dt = 1 / HZ
    observation_space = SimpleNamespace(shape=(17,), low=np.full(17, -1.), high=np.ones(17), dtype=np.float64)
    def __init__(self):
        self.unwrapped = self
        self.data = SimpleNamespace()
        self.datafile = np.load(FILE, allow_pickle=False)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.datafile.close()

    def read_obs(self):
        self.data.qpos = self.positions[self.i]
        self.data.qvel = self.velocities[self.i]
        return np.r_[self.data.qpos[1:], self.data.qvel].astype('f8')

    def reset(self, *, seed, options=None):
        self.seed = seed
        self.i = 0
        self.positions, self.velocities, self.forces = [self.datafile[k+str(seed)] for k in 'pvf']
        return self.read_obs(), {}

    def step(self, act):
        self.i += 1
        stop = self.seed == STARTS[-1] and self.i == 200
        return self.read_obs(), 0., stop, self.i==STEPS, {'x_velocity':0.}


class GymWrapper:
    def __init__(self, env):
        self.env = self.unwrapped = env
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        self.env.__exit__(*exc)


class RecordedProbe:
    def __init__(self, env):
        self.env = env
        self.mg = META['mg_N']
    def step(self): raise RuntimeError
    def traced(self):
        return self.env.forces[:self.env.i*4]


def mock_action(policy, norm, obs):
    assert obs.shape==(policy,)
    return np.zeros(6)


class EvaluationTests(unittest.TestCase):
    def test_speed(self):
        for order in (0,1):
            x=np.r_[0.,np.cumsum([target(t, order)/125 for t in range(STEPS)])]
            success=score(x,order,full=True,walk=True)
            self.assertTrue(success['succeeds'])
            self.assertAlmostEqual(success['response_m_s'],.4)
            self.assertFalse(score(x,order,full=True,walk=False)['succeeds'])
            self.assertFalse(score(x,1-order,full=True,walk=True)['succeeds'])
            self.assertFalse(score(np.arange(STEPS+1)*1.3/125,order,full=True,walk=True)['meets_speed'])

    def test_panel(self):
        for panel in (STARTS[:-1], [1]*20, STARTS[:-1]+[-1]):
            with self.assertRaises(ValueError):
                e._panel('Rapid',panel,True)

    def test_aggregate(self):
        rows=[]
        for i in range(20):
            rows.append(dict(full=i!=0,terminated=i==0,gait=i>=2,order=i%2,
                         symptom=None if i<=2 else i==3, meets_speed=i%2==1,
                         mae_m_s=.1, response_m_s=.25))
        summary=e._aggregate(dict(rows=rows, walking=18, full=19, symptom_n=1,unscored=1))
        self.assertEqual(summary['maintained'],16)
        self.assertEqual(summary['tracking'],9)
        self.assertEqual(summary['joint'],8)
        self.assertEqual(summary['falls'],1)

    def test_trajectory(self):
        assert sha256(FILE.read_bytes()).hexdigest()==META['sha256']
        norm = SimpleNamespace(training=False,norm_reward=False)
        mocks=dict(gymnasium=SimpleNamespace(make=lambda task: TraceReplay(), Wrapper=GymWrapper,
                                               spaces=SimpleNamespace(Box=lambda **kwargs: SimpleNamespace(**kwargs))),
                   sensors=SimpleNamespace(ForceProbe=RecordedProbe),
                   sample=SimpleNamespace(TASK='Walker2d-v5',action=mock_action))
        with patch.dict(sys.modules, mocks), tempfile.TemporaryDirectory(dir=BASE) as path:
            previous=None
            for track, commands in [('Flight',False), ('Flight', True), ('Toe',True), ('Rapid',True)]:
                dest=Path(path)/(track+str(commands))
                summary=e.evaluate(17+int(commands),norm,track,STARTS,dest,commands=commands)
                self.assertEqual(summary, e.rescore(dest))
                self.assertEqual(summary, json.loads((dest/'score.json').read_text()))
                self.assertEqual(summary['falls'],1)
                self.assertEqual(summary['full'],19)
                self.assertIsNone(summary['rows'][-1]['symptom'])
                self.assertIsNone(summary['rows'][-1]['mae_m_s'])
                self.assertEqual([r['order'] for r in summary['rows']],[0,1]*10)
                self.assertEqual(sum(r['meets_speed'] and r['gait'] for r in summary['rows']),summary['tracking'])
                for i,r in enumerate(summary['rows'][:-1]):
                    with np.load(FILE, allow_pickle=False) as panel:
                        metrics=score(panel['p'+str(r['start'])][:,0],i%2,full=True,walk=r['gait'])
                    self.assertTrue(all(r[k]==v for k,v in metrics.items()))
                with self.assertRaises(FileExistsError):
                    e.evaluate(18,norm,track,STARTS,dest,commands=True)
                if track=='Flight':
                    if previous is not None:
                        self.assertEqual(summary['rows'],previous['rows'])
                    previous=summary
                print(track,commands,summary['walking'],summary['maintained'],summary['tracking'])
                with (dest/'trajectories.npz').open('ab') as stream:
                    stream.write(b'x')
                with self.assertRaisesRegex(ValueError,'checksum'):
                    e.rescore(dest)


if __name__=='__main__': unittest.main()
