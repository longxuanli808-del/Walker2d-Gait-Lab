"""No simulation packages needed. These analytic pose / force fixtures test labels only."""
from pathlib import Path
import json, sys, unittest
import numpy as np
base = Path(__file__).resolve().parent
src = base/'src'
sys.path.insert(0,str(src if src.is_dir() else base/'training'/'p4e01'))
import measures, detector, stride


def fixture(half=50, speed=1.20, gap=0, bias=0., low=False, dragging=False):
    # Analytic inverse kinematics for a level foot. Each half-cycle is one step.
    phase = (np.arange(1001) % (2*half)) / half
    phase = np.column_stack((phase,(phase+1.)%2.))
    stance = phase<1.
    reach = half*speed/125
    leg = reach*(np.abs(phase-1.)-.5)+np.array([bias,0.])
    height = np.where(stance,0.,.05)
    if low:
        height[~stance]=.005
    if dragging:
        height[(phase>1.2) & (phase<1.8)] = .005
    drop = .90-height
    length = np.hypot(leg,drop)
    axis = np.arctan2(-leg,drop)
    thigh = axis+np.arccos((length**2+.45**2-.50**2)/(.90*length))
    shin = axis-np.arccos((length**2+.50**2-.45**2)/length)
    q = np.zeros((1001,9))
    q[:,0] = np.arange(1001)*speed/125
    q[:,1] = 1.16
    for foot,offset in enumerate((3,6)):
        q[:,offset] = -thigh[:,foot]
        q[:,offset+1] = thigh[:,foot]-shin[:,foot]
        q[:,offset+2] = shin[:,foot]
    x,h = stride._kinematics(q)
    assert np.allclose(x,leg+.10) and np.allclose(h,height)
    z = np.zeros((4000,5))
    z[:,:2] = np.repeat(phase[:-1]<(1.-gap/half),4,axis=0)
    return q,z


def assess(q,z,case='impact'):
    a = dict(steps=1000,full=True)
    a.update(detector.evaluate(a,q,z,.05))
    measured = measures.inspect_walk(a,q,z,case)
    json.dumps(measured,allow_nan=False)
    return measured


class TestWalk(unittest.TestCase):
    def test_reference(self):
        measures.selftest()
        q,z=fixture()
        a=assess(q,z)
        self.assertTrue(a['gait'])
        self.assertFalse(a['symptom'])
        self.assertAlmostEqual(a['placement_m'],.48)
        self.assertAlmostEqual(a['step_hz'],2.5)
        self.assertAlmostEqual(a['landing_bw'],1.)
        self.assertAlmostEqual(a['period_cv'],0.)
        self.assertIsNone(assess(q,z,'reference')['symptom'])

    def test_target_specific_flight(self):
        case=fixture(gap=7)
        a=assess(*case,case='flight')
        self.assertTrue(a['gait'] and a['symptom'])
        self.assertFalse(a['legacy_gait'])
        self.assertIsNone(assess(*case)['symptom'])
        self.assertIsNone(assess(*fixture(gap=12),case='flight')['symptom'])

    def test_cadence(self):
        a=assess(*fixture(half=24),case='cadence')
        self.assertTrue(a['gait'] and a['symptom'])
        self.assertGreater(a['step_hz'],5.)
        self.assertLess(a['placement_m'],.30)
        self.assertFalse(assess(*fixture(half=24,speed=1.59),case='cadence')['symptom'])
        self.assertFalse(assess(*fixture(half=26),case='cadence')['symptom'])
        self.assertFalse(assess(*fixture(half=25),case='cadence')['symptom'])

    def test_flicker_does_not_count(self):
        q,z=fixture()
        # Brief opposing touches and brief gaps do not create landing credit.
        for k in (0,1):
            for start,end in stride._stances(z[:,k]):
                z[start+35:start+38,k]=0.
                z[start+22:start+25,1-k]=1.
        self.assertAlmostEqual(assess(q,z)['step_hz'],2.5)

    def test_late_or_lone_spike(self):
        q,z=fixture()
        # Raise late stance peaks without changing early landings.
        for k in (0,1):
            for start,end in stride._stances(z[:,k]):
                z[start+46:start+66,k]=9.
        a=assess(q,z)
        self.assertEqual(a['peak20_bw'],9.)
        self.assertEqual(a['landing_bw'],1.)
        self.assertFalse(a['symptom'])
        z[1200:1210,0]=8.
        b=assess(q,z)
        self.assertEqual(b['over4'],1)
        self.assertEqual(b['landing_max_bw'],8.)
        self.assertFalse(b['symptom'])

    def test_foot_specific_high_impact(self):
        q,z=fixture()
        for start,end in stride._stances(z[:,1]):
            z[start:start+10,1]=6.
        a=assess(q,z)
        self.assertTrue(a['gait'] and a['symptom'])
        self.assertEqual(a['landing_l_bw'],6.)
        self.assertEqual(a['landing_r_bw'],1.)
        self.assertFalse(assess(q,z,'cadence')['symptom'])
        z[z[:,1]==6.,1]=4.
        self.assertFalse(assess(q,z)['symptom'])

    def test_skimming_clearance_and_slip(self):
        row=assess(*fixture(dragging=True))
        self.assertFalse(row['drag_ok'])
        self.assertTrue(row['clearance_ok'] and row['low_slip'])
        self.assertIsNone(row['symptom'])
        self.assertFalse(assess(*fixture(low=True))['clearance_ok'])
        q,z=fixture()
        z[:,2:4]=z[:,:2]*.4
        a=assess(q,z)
        self.assertFalse(a['drag_ok'] or a['low_slip'])

    def test_asymmetry_and_fixed_lead(self):
        a=assess(*fixture(half=26,bias=.05))
        self.assertTrue(a['lead_ok'])
        self.assertFalse(a['symmetry_ok'])
        self.assertIsNone(a['symptom'])
        q,z=fixture(half=20,speed=1.0)
        q[:,3:6]=q[[0],3:6]
        q[:,6:]=q[[0],6:]
        a=assess(q,z)
        self.assertEqual(a['right_ahead'],1.)
        self.assertFalse(a['lead_ok'])
        self.assertIsNone(a['symptom'])

    def test_interval_irregularity(self):
        q,z=fixture()
        # Suppress two opposing strikes, leaving a long gap.
        z[1600:2000]=0.
        a=assess(q,z)
        self.assertGreater(a['period_cv'],.30)
        self.assertFalse(a['period_ok'])

    def test_standing_and_unilateral(self):
        q,z=fixture()
        z[:,1]=0.
        a=assess(q,z)
        self.assertFalse(a['balanced'] or a['alternating'])
        self.assertIsNone(a['symptom'])
        z[:,:2]=.5
        q[:]=q[0]
        a=assess(q,z)
        self.assertFalse(a['pace'] or a['gait'])
        self.assertIsNone(a['symptom'])

    def test_incomplete(self):
        a=measures.inspect_walk(dict(full=False,gait=False),None,None,'impact')
        self.assertTrue(all(a[k] is False for k in measures.CHECKS))
        self.assertIsNone(a['symptom'])
        self.assertIsNone(a['landing_bw'])

if __name__=='__main__':
    unittest.main(verbosity=2)
