"""Check verifier math on calibration data without copying or altering trained models."""
from pathlib import Path
import json
import itertools
import tempfile
import unittest
import zipfile

import verify

DIAG = Path(__file__).resolve().parent.parent / 'p4/archive/results/p4walk01/diagnostics'


def old_data(path, new_case):
    """Adapt an unrelated Phase 4 trace in memory for a consistency test."""
    meta = json.loads(path.with_suffix('.json').read_bytes())
    scores = json.loads(path.with_suffix('.scores.json').read_bytes())
    meta['group'] = new_case + meta['group'][-1]
    with zipfile.ZipFile(path) as bundle:
        for row in scores['episodes']:
            if not row['full']:
                row.update(peak20_bw=None, symptom=None)
                continue
            force = verify.floats(bundle, 'f'+str(row['start']), (4000, 5))
            loads = (a+b for a, b in zip(force[2500::5], force[2501::5]))
            prefix = list(itertools.accumulate(loads, initial=0.))
            row['peak20_bw'] = max((b-a)/10 for a, b in zip(prefix, prefix[10:]))
            row['symptom'] = None
            if row['eligible'] and row['pace']:
                row['symptom'] = row['switches'] >= 36 if new_case == 'cadence' else row['peak20_bw'] > 4
    return meta, scores


class Calibration(unittest.TestCase):
    def test_boundaries(self):
        valid = dict(eligible=True, pace=True, switch_hz=5, peak20_bw=4)
        for case in ('cadence','impact'):
            self.assertIs(verify.target_event(case, valid), False)
            self.assertIs(verify.target_event(case, dict(valid, switch_hz=36/7, peak20_bw=4.01)), True)
            self.assertIsNone(verify.target_event(case, dict(valid, pace=False)))
            self.assertIsNone(verify.target_event(case, dict(eligible=False)))

    def test_rolling(self):
        for j in (0, 107, 3490):
            a = [0.]*3500
            b = a.copy()
            a[j:j+5] = [3.]*5
            b[j:j+10] = [2.5]*10
            self.assertEqual(verify.peak20_bw(a,b), 4)
        self.assertEqual(verify.peak20_bw([40]+[0.]*3499,[0.]*3500),4)
        self.assertEqual(verify.peak20_bw([5]+[0.]*3499,[0.]*3499+[7]),.7)
        with self.assertRaises(ValueError):
            verify.peak20_bw([0.]*3499,[0.]*3499)

    def test_recorded(self):
        starts = {}
        n = 0
        for trace in sorted(DIAG.glob('*.npz')):
            case = 'cadence' if 'load' in trace.name else 'impact'
            meta, scores = old_data(trace,case)
            n += verify.verify_bundle(trace, meta, scores, starts)
        self.assertEqual((n, len(starts)), (360,120))

    def test_negative(self):
        trace = DIAG/'s6103-load1-10M.npz'
        for case, field in [('cadence','symptom'),('impact','peak20_bw')]:
            meta, scores = old_data(trace,case)
            row = scores['episodes'][0]
            row[field] = not row[field] if field == 'symptom' else row[field] + .05
            with self.assertRaisesRegex(ValueError, field):
                verify.verify_bundle(trace, meta, scores, {})

    def test_counts(self):
        # Simulated summary to test gate boundaries and rejection of edited counts.
        scored, results = {}, []
        for seed in (100,200):
            for case in ('cadence','impact'):
                counts = {}
                for arm, hits in ((0,6),(1,2)):
                    rows = [
                        dict(eligible=True, pace=True, full=True, symptom=i<hits,
                             gait=i<16, start=i, post_speed=1.3, signed_mean_deg=0.,
                             tilt_deg=1., unloaded=.01, minor=.42, switch_hz=3.,
                             peak20_bw=2.1, slip_fraction=0.) for i in range(20)
                    ]
                    scored[(case+str(arm),seed,10000000)] = rows
                    counts['R'+str(arm)] = dict(total=20, full=20, pace_n=20,
                        symptom_n=hits, walking=16, speed=1.3, signed_mean_deg=0.,
                        abs_tilt_deg=1., unloaded=.01, minor=.42, switch_hz=3.,
                        peak20_bw=2.1, slip=0.)
                results.append(dict(seed=seed, stage='validation', case=case,
                     steps=10000000, matched=20, starts=list(range(20)),
                     R0_hits=6, R1_hits=2, passed=True,
                     gates=dict(matched=True, observed=True, resolved=True, walking=True),
                     **counts))
        data = dict(results=results, verdict=dict(cadence='QUALIFIED', impact='QUALIFIED'))
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
            file = Path(folder)/'counts.json'
            file.write_text(json.dumps(data))
            self.assertEqual(verify.check_summary(file,scored),4)
            data['results'][0]['R1_hits'] = 1
            file.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'R1_hits'):
                verify.check_summary(file,scored)


if __name__ == '__main__':
    unittest.main()
