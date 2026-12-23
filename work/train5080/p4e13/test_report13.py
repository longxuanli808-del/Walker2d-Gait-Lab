"""Exercise the flight report on historical scores and isolated test fixtures."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import report13 as report


OLD = report.HERE.parent / 'p4e6/archive/results/p4e06'


class FlightReportTests(unittest.TestCase):
    def setUp(self):
        self.x, self.y = [report.trials(OLD, 'Development', arm, 2) for arm in ('R0', 'R1')]

    def test_historical_results(self):
        x = report.summarize('Development','R0',2,self.x)
        y = report.summarize('Development','R1',2,self.y)
        self.assertEqual((x['walking'],x['excess_flight'],x['strict_walks']), (19,19,0))
        self.assertAlmostEqual(x['mean_unsupported_fraction'], .1168270677)
        self.assertEqual((y['walking'], y['median_early_s'], y['excess_flight']), (0,1.68,None))
        paired = report.compare('Development',2,self.x,self.y)
        self.assertEqual((paired['matched'],paired['r1_events'],paired['comparison']), (0,None,'Unassessable'))
        self.assertFalse(paired['screen_pass'])

    def test_matched_speed_and_validity(self):
        repaired = [dict(r, unloaded=.10, symptom=False) if r['gait'] else r for r in self.x]
        paired = report.compare('Development',10,self.x,repaired)
        self.assertEqual((paired['matched'],paired['resolved'],paired['screen_pass']), (19,19,True))
        mismatched = [dict(r,post_speed=r['post_speed']+.21) if r['gait'] else r for r in repaired]
        self.assertEqual(report.compare('Development',10,self.x,mismatched)['matched'],0)
        repaired[0]['initial_hash'] = 'bad'
        with self.assertRaisesRegex(ValueError,'paired initial states'):
            report.compare('Development',10,self.x,repaired)

    def test_isolated_archive(self):
        # Repeat known scores in a temporary directory to test the integrated build.
        with TemporaryDirectory() as temp:
            root = Path(temp)
            d = root/'diagnostics'
            d.mkdir()
            for split,(start,levels) in report.SPLITS.items():
                suffix = '-hold' if split=='Held-out' else ''
                for arm,rows,checkpoints in [(0,self.x,[2]), (1,self.y,levels)]:
                    for step in checkpoints:
                        tag = f's37401-flight{arm}-{step}M{suffix}'
                        data = [dict(r,start=start+i,initial_hash=str(start+i)) for i,r in enumerate(rows)]
                        (d/f'{tag}.scores.json').write_text(json.dumps(dict(label=tag,episodes=data)))
            dest = root/'report'
            text = report.build(root,dest).read_text()
            self.assertIn('No speed-matched pair qualified.', text)
            self.assertIn('1.680', text)
            for name,count in [('Pairs',7),('Summary',9)]:
                with (dest/f'Phase4E13-{name}.csv').open(newline='') as f:
                    self.assertEqual(len(list(csv.DictReader(f))),count)
            data[0]['symptom'] = False
            (d/f'{tag}.scores.json').write_text(json.dumps(dict(label=tag,episodes=data)))
            with self.assertRaisesRegex(ValueError,'Invalid event'):
                report.build(root,dest)


if __name__ == '__main__':
    unittest.main()
