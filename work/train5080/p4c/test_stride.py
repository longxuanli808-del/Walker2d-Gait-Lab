"""Run /opt/anaconda3/bin/python3 -B -m unittest test_stride on the training archive."""
from pathlib import Path
import unittest, sys, json
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'src'))
import stride


def fixture(offset=0., lift=(.04,.04)):
    """Construct consistent planar geometry using inverse kinematics. No policy needed."""
    q = np.zeros((1001,9))
    q[:,1] = 1.04
    z = np.zeros((4000,5))
    for k in (0,1):
        f = np.arange(4000)
        phase = (f+200*k) % 400
        z[:,k] = (phase < 200).astype(float)
        u = ((np.arange(1001)+50*k)%100)/100
        x = .2*np.cos(2*np.pi*u) + offset*(.5-k)
        dz = .84-.06-lift[k]*np.maximum(0,-np.sin(2*np.pi*u))
        theta = np.arccos((x*x+dz*dz-.45**2-.5**2)/(.45))
        a = np.arctan2(-x,dz) - np.arctan2(.5*np.sin(theta), .45+.5*np.cos(theta))
        i = 3+3*k
        q[:,i] = -a
        q[:,i+1] = -theta
        q[:,i+2] = a+theta
    return q,z


class TestStride(unittest.TestCase):
    def test_smoke(self):
        stride.selftest()

    def test_symmetric(self):
        row=stride.measure(*fixture())
        self.assertTrue(row['stride_ok'])
        self.assertAlmostEqual(row['step_r'],.4)
        self.assertAlmostEqual(row['step_l'],.4)
        self.assertAlmostEqual(row['clear_l'],.04)
        self.assertAlmostEqual(row['clear_r'],.04)
        self.assertAlmostEqual(row['step_asym'],0.)
        self.assertGreaterEqual(row['lead_changes'],16)
        json.dumps(row,allow_nan=False)

    def test_permanent_lead_in_both_directions(self):
        for sign in (-1,1):
            row=stride.measure(*fixture(.45*sign))
            self.assertFalse(row['lead_ok'])
            self.assertEqual(row['lead_changes'],0)
            self.assertEqual(row['right_ahead'],float(sign>0))
            self.assertIsNone(row['step_asym'])
            self.assertFalse(row['stride_ok'])

    def test_step_difference(self):
        for delta in (.12,-.12):
            row=stride.measure(*fixture(delta))
            self.assertTrue(row['lead_ok'])
            self.assertAlmostEqual(row['step_asym'],.6)
            self.assertFalse(row['symmetry_ok'])
            self.assertFalse(row['stride_ok'])

    def test_low_clearance(self):
        for h in ((.003,.07),(.07,.003)):
            row=stride.measure(*fixture(lift=h))
            self.assertTrue(row['symmetry_ok'] and row['lead_ok'])
            self.assertFalse(row['clearance_ok'])
            self.assertFalse(row['stride_ok'])

    def test_force_spikes(self):
        q,z=fixture()
        z[:,:2]=0
        for i in range(0,3997,160):z[i:i+3,i//160%2]=.9
        row=stride.measure(q,z)
        self.assertEqual(row['strikes_r']+row['strikes_l'],0)
        self.assertFalse(row['stride_ok'])

    def test_contact_suppression(self):
        f = np.zeros(600)
        f[10:110]=.2
        f[110:129]=0
        f[129:200]=.9
        f[220:225]=.5
        f[300:320]=.7
        self.assertEqual(stride._stances(f),[(10,200),(300,320)])

    def test_exclude_startup_and_endpoint(self):
        q,z=fixture()
        row=stride.measure(q,z)
        q[:125]=0
        q[-1]=0
        z[:500]=0
        self.assertEqual(row,stride.measure(q,z))

    def test_incomplete(self):
        q,z=fixture()
        with self.assertRaises(ValueError):stride.measure(q[:-1],z)
        with self.assertRaises(ValueError):stride.measure(q,z[:-1])
        q[139,3]=np.nan
        with self.assertRaises(ValueError):stride.measure(q,z)

    def test_regression_pair9(self):
        for arm in ('0','1'):
            path=HERE.parent / ('p4/archive/results/p4walk01/diagnostics/s6103-load'+arm+'-10M.npz')
            with np.load(path,allow_pickle=False) as z:
                rows=[stride.measure(z['p'+str(i)],z['f'+str(i)]) for i in range(150200,150220)]
            self.assertEqual(sum(r['stride_ok'] for r in rows),0)
            self.assertEqual(sum(r['lead_ok'] for r in rows),20 if arm=='0' else 0)
            if arm=='1':
                self.assertTrue(all(r['right_ahead']==1 and r['lead_changes']==0 for r in rows))

    def test_geometry_in_80_independent_mujoco_trials(self):
        past=HERE.parent/'p4b'
        refs={(e['group'],e['start']):e for e in json.loads((past/'footlead.json').read_text())}
        for f in (past/'archive/results/p4b01/diagnostics').glob('s71*.npz'):
            rec=json.loads(f.with_suffix('.json').read_text())
            with np.load(f,allow_pickle=False) as z:
                for i in rec['starts']:
                    q=z['p'+str(i)].astype(float)
                    p,h=stride._kinematics(q[125:1000])
                    delta=p[:,0]-p[:,1]
                    ref=refs.pop((rec['group'],i))
                    self.assertAlmostEqual(100*delta.mean(),ref['mean_lead_cm'])
                    self.assertAlmostEqual(100*delta.min(),ref['min_lead_cm'])
                    self.assertAlmostEqual(100*delta.max(),ref['max_lead_cm'])
                    self.assertAlmostEqual((delta>0).mean(),ref['right_lead'])
                    # Verify that substantial force on the flat floor occurs at contact height.
                    force=z['f'+str(i)][500::4,:2]
                    self.assertLess(h[force>.05].max(),1e-4)
        self.assertFalse(refs)

if __name__=='__main__':unittest.main()
