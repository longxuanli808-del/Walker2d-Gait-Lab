"""Deterministic detector checks. Fixtures are kinematic signals, not policy fits."""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE/'flight')]
import detector
import heel
import measures
import stride


def fixture(lead=.36, frames=36, *, bias=0., heel_up=False, swing=.05, tilt=0.):
    """Construct alternating support and solve planar leg angles for given poses.

    The planted foot center is stationary. Each swing advances it two steps.
    The auxiliary tilt rotates joints to keep the same foot trajectories.
    """
    t = np.arange(1001)
    q = np.zeros((1001,9))
    z = np.zeros((4000,5))
    q[:,0] = lead*t/frames
    q[:,2] = np.deg2rad(tilt)
    q[:,1] = .84+.20*np.cos(q[:,2])
    pitch = np.arcsin(.04/.2) if heel_up else 0.
    for k,j in enumerate((3,6)):
        phase = (t + k*frames) % (2*frames) / frames
        z[:,k] = (phase[:-1] < 1).repeat(4)
        s = np.maximum(phase-1.,0.)
        x = lead*(.5-phase+2*s*s*(3-2*s)) + (bias if k==0 else 0.)
        dx = .10*np.cos(pitch)-x
        dz = .84-.06-.20*np.sin(pitch)-swing*np.sin(np.pi*s)**2
        bend = np.arccos((dx**2+dz**2-.45**2-.50**2)/(.90*.50))
        upper = np.arctan2(dx,dz) - np.arctan2(.50*np.sin(bend),.45+.50*np.cos(bend))
        q[:,j] = q[:,2]-upper
        q[:,j+1] = -bend
        q[:,j+2] = upper+bend-pitch
    return q.astype('f4'),z.astype('f4')


def score(q,z,case='cadence'):
    full = len(q)==1001
    trial = dict(steps=len(q)-1, full=full)
    row = detector.evaluate(trial,q,z,.05)
    result = measures.inspect_walk({**trial,**row},q,z,case)
    json.dumps(result,allow_nan=False)
    return result


def check():
    measures.selftest()
    detector.selftest()
    heel.selftest()
    for lead,frames in ((.36,36),(.116,12),(.08,8)):
        q,z = fixture(lead,frames)
        row = score(q,z)
        assert row['gait'] and row['basic_gait'] and row['symptom']==(lead<.30)
        assert abs(row['step_hz']-125./frames)<1e-6
        assert abs(row['placement_m']-lead)<1e-6
        assert row['forward_share_r']==row['forward_share_l']==1.
        assert stride.measure(q,z)['stride_ok']
        for case in ('flight','toe','reference'):
            arm = score(q,z,case)
            assert arm['gait'] and arm['fast_short']==row['fast_short']
            assert not heel.inspect(dict(arm),q,z)['persistent_toe']

    q,z = fixture(.116,12,heel_up=True)
    row = score(q,z,'flight')
    assert row['gait'] and row['fast_short'] and not row['symptom']
    assert heel.inspect(dict(row),q,z)['persistent_toe']
    assert score(q,z,'cadence')['symptom']

    q,z = fixture()
    unilateral = z.copy()
    unilateral[:,1] = 0
    unilateral[:,0] *= 2
    failed = score(q,unilateral)
    assert failed['unilateral'] and not failed['balanced'] and not failed['gait']
    assert failed['symptom'] is None
    together = z.copy()
    together[:,1] = together[:,0]
    paired = score(q,together)
    assert not paired['alternating'] and not paired['period_ok'] and not paired['gait']
    assert paired['transfers_r']==paired['transfers_l']==0
    slide = z.copy()
    slide[:,2:4] = .40
    slipping = score(q,slide)
    assert not slipping['low_slip'] and not slipping['gait']
    drag = score(*fixture(swing=.002))
    assert not drag['drag_ok'] and not drag['clearance_ok'] and not drag['gait']
    biased = score(*fixture(bias=.08))
    assert not biased['symmetry_ok'] and not biased['gait']
    lean = score(*fixture(tilt=15.))
    assert not lean['upright'] and not lean['gait']
    stopped = q.copy()
    stopped[:,0] = 0
    idle = score(stopped,z)
    assert not idle['eligible'] and not idle['gait']
    ended = score(q[:201],z[:800])
    assert not ended['basic_gait'] and not ended['gait'] and ended['symptom'] is None
    print('Stride, contact, toe, rapid, flight and failure-control fixtures passed.',flush=True)


if __name__=='__main__':
    check()
