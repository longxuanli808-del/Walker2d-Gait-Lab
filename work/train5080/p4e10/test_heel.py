"""Offline tests for the supplemental heel-lowering screen, including historical data."""
from pathlib import Path
import json
import sys
import unittest
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here/'src'))
sys.path.insert(1, str(here.parent/'p4e7/src'))
import heel


class TestHeel(unittest.TestCase):
    def test_analytic(self):
        heel.selftest()

    def test_geometry(self):
        q = np.zeros((12, 9))
        q[:, 1] = 1.31
        q[:, 5] = -np.pi / 6
        q[:, 8] = np.pi / 6
        h, a = heel._geometry(q)
        np.testing.assert_allclose(h, .10)
        np.testing.assert_allclose(a[:, 0], 30.)
        np.testing.assert_allclose(a[:, 1], -30.)
        _, lowest = heel.stride._kinematics(q)
        np.testing.assert_allclose(lowest[:, 0], 0., atol=1e-12)
        np.testing.assert_allclose(lowest[:, 1], .10)

    def test_gap(self):
        # A low heel during an unloaded interval cannot count as heel lowering.
        force = np.zeros(240)
        force[41:61] = force[70:90] = 1.
        h = np.full(60,.1)
        h[16:18] = .01
        levels = heel._stance_levels(force,h)
        self.assertEqual(levels.tolist(), [.1])
        h[18:20] = .01
        self.assertEqual(heel._stance_levels(force,h).tolist(), [.01])

    def test_insufficient_support(self):
        q = np.zeros((1001,9))
        z = np.zeros((4000,5))
        with self.assertRaisesRegex(ValueError, 'three complete'):
            heel.inspect(dict(full=True, gait=True),q,z)
        z[1000, 0] = np.nan
        with self.assertRaisesRegex(ValueError, 'Invalid'):
            heel.inspect(dict(full=True, gait=False),q,z)

    def test_prior_archive(self):
        source = here.parent / 'p4e7/archive/results/p4e07/diagnostics'
        if not source.exists():
            self.skipTest('No local 4E.7 archive')
        expected = {'0-8': (20,0,699,0), '1-8': (19,19,433,433), '1-10': (6,6,143,143)}
        count = 0
        for p in sorted(source.glob('s47401-cadence*-*M.npz')):
            rows = json.loads(p.with_suffix('.scores.json').read_bytes())['episodes']
            with np.load(p,allow_pickle=False) as z:
                for r in rows:
                    original = r.copy()
                    s = str(r['start'])
                    heel.inspect(r,z['p'+s],z['f'+s])
                    self.assertTrue(all(original[k]==r[k] for k in original if k!='symptom'))
                    self.assertEqual(r['symptom'] is not None,r['gait'])
                    self.assertTrue(all(k in r for k in heel.FIELDS))
            count += len(rows)
            json.dumps(rows,allow_nan=False)
            fit = p.stem.split('cadence')[-1].removesuffix('M')
            if fit in expected:
                good = [r for r in rows if r['gait']]
                actual = (len(good),sum(r['symptom'] for r in good),
                          sum(r['stances_r']+r['stances_l'] for r in good),
                          sum(r['missed_lower_r']+r['missed_lower_l'] for r in good))
                self.assertEqual(actual,expected[fit])
        self.assertEqual(count,200)


if __name__=='__main__':
    unittest.main()
