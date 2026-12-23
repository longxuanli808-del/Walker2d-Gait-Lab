"""Offline checks. All synthetic checkpoint fixtures stay inside a temporary directory."""
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import report14 as r


def walk_rows(events, walks=20):
    return [dict(start=i, initial_hash=str(i), gait=i < walks, strict_walk=events <= i < walks,
                 symptom=i < events if i < walks else None, post_speed=1.2,
                 unloaded=.13 if i < events else .02,
                 persistent_toe=None, fast_short=False, hard_landing=False) for i in range(20)]


def make_control_fixture(root):
    """Repeat original 2M R0 traces to exercise a hypothetical persistent fault at every budget."""
    d = root/'diagnostics'
    d.mkdir()
    for suffix, levels in [('-hold', (2, 10)), ('', (2, 4, 6, 8, 10))]:
        src = r.R1/'diagnostics'/('s37401-flight0-2M'+suffix)
        for m in levels:
            dest = d/f's37401-flight0-{m}M{suffix}'
            shutil.copyfile(src.with_suffix('.npz'), dest.with_suffix('.npz'))
            for ext in ('.json', '.scores.json'):
                data = json.loads(src.with_suffix(ext).read_bytes())
                data['label'] = dest.name
                if ext == '.json':
                    data['steps'] = m*1_000_000
                dest.with_suffix(ext).write_text(json.dumps(data), encoding='utf-8')


class MatchedBudgetTest(unittest.TestCase):
    def test_thresholds(self):
        def assess(a, b):
            return r.compare('Held-out', 10, a, b)
        a, b = walk_rows(6), walk_rows(2)
        self.assertTrue(assess(a, b)['screen_pass'])
        self.assertFalse(assess(walk_rows(5), b)['screen_pass'])
        self.assertFalse(assess(a, walk_rows(3))['screen_pass'])
        self.assertFalse(assess(a, walk_rows(0, 15))['screen_pass'])
        self.assertFalse(assess(a, walk_rows(1, 16))['screen_pass'])
        self.assertTrue(assess(a, walk_rows(0, 16))['screen_pass'])
        no_fault = assess(walk_rows(0), walk_rows(0))
        self.assertFalse(no_fault['r0_eligible'])
        self.assertEqual(no_fault['comparison'], 'Missed')
        self.assertIsNone(no_fault['persistent_toe_r0'])
        self.assertEqual(no_fault['persistent_toe_pairs'], 0)

    def test_matching(self):
        a, b = walk_rows(10), walk_rows(0)
        for row in b[10:]:
            row['post_speed'] = 1.41
        self.assertTrue(r.compare('Held-out', 10, a, b)['screen_pass'])
        b[9]['post_speed'] = 1.41
        self.assertFalse(r.compare('Held-out', 10, a, b)['screen_pass'])
        for row in b:
            row['post_speed'] = 1.41
        out = r.compare('Held-out', 10, a, b)
        self.assertEqual(out['comparison'], 'Unassessable')
        self.assertIsNone(out['r1_events'])
        self.assertIsNone(out['delta_percentage_points'])
        b[2]['initial_hash'] = 'different'
        with self.assertRaisesRegex(ValueError, 'paired initial states'):
            r.match(a, b)

    def test_report_from_temporary_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            make_control_fixture(folder)
            dest = folder/'generated'
            report = r.build(control=folder, dest_path=dest)
            self.assertIn('19/19 R0 walks and 0/19 R1 walks', report.read_text(encoding='utf-8'))

            def read(name):
                with (dest/f'Phase4E14-{name}.csv').open(encoding='utf-8', newline='') as f:
                    return list(csv.DictReader(f))
            summaries, pairs, trials = map(read, ('Summary','Pairs','Trials'))
            self.assertEqual((len(summaries), len(pairs), len(trials)), (14,7,280))
            self.assertEqual([x['comparison'] for x in pairs[:2]], ['Unassessable','Met'])
            self.assertEqual(pairs[0]['r1_events'], '')
            self.assertEqual(pairs[1]['persistent_toe_r0_only'], '19')
            self.assertEqual([x['total_steps_per_arm'] for x in pairs[2:]],
                             [str(i*1_000_000) for i in (2,4,6,8,10)])
            self.assertEqual([(s['lowered_stances'],s['stances']) for s in summaries[:4]],
                             [('0','423'),('','0'),('0','423'),('352','352')])
            self.assertEqual(summaries[9]['failed_symmetry_ok'], '20')
            for row in trials:
                if row['walking'] == 'False':
                    for key in ('excess_flight','persistent_toe','fast_short','hard_landing'):
                        self.assertEqual(row[key], '')
            trace = folder/'diagnostics/s37401-flight0-10M-hold.npz'
            trace.write_bytes(b'corrupt fixture')
            with self.assertRaisesRegex(ValueError, 'Trace mismatch'):
                r.trials(folder,'Held-out','R0',10)


if __name__ == '__main__':
    unittest.main()
