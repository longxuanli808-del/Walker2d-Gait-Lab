"""Offline checks. Synthetic fixtures are created and removed inside temporary directories."""
import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import report15 as r


def fixture(root):
    """Exercise all labels and the held-out versus fresh decision with archived sample data."""
    out = root/'diagnostics'
    out.mkdir()
    for split,levels in [(r.HOLD,[r.END]),(r.FRESH,[r.END]),(r.DEV,r.LEVELS)]:
        for steps in levels:
            src_split = r.HOLD if split==r.HOLD else r.DEV
            ref = r.END if split==r.HOLD else r.BASE if split==r.FRESH else max(k for k in r.SHARED if k<=steps)
            source = r.HIST/'diagnostics'/r.label(r.OLD,ref,src_split)
            tag = r.label(r.PLAN,steps,split)
            target = out/tag
            npz = target.with_suffix('.npz')
            if split==r.FRESH:
                with np.load(source.with_suffix('.npz'),allow_pickle=False) as raw:
                    np.savez_compressed(npz,**{k[0]+str(int(k[1:])+98000):raw[k] for k in raw.files})
            else:
                shutil.copyfile(source.with_suffix('.npz'),npz)
            for ext in ('.json','.scores.json'):
                data=json.loads(source.with_suffix(ext).read_bytes())
                data['label']=tag
                if ext=='.json':
                    data['steps']=steps
                    data['sha256']=hashlib.sha256(npz.read_bytes()).hexdigest()
                if split==r.FRESH:
                    if ext=='.json':
                        data['starts']=list(range(560000,560020))
                    for row in data['episodes']:
                        row['start']+=98000
                        row['initial_hash']=hashlib.sha256(str(row['start']).encode()).hexdigest()
                target.with_suffix(ext).write_text(json.dumps(data),encoding='utf-8')


class TestPlanA(unittest.TestCase):
    def test_eligibility(self):
        self.assertFalse(r.baseline(0,None))
        self.assertFalse(r.baseline(15,15))
        self.assertTrue(r.baseline(16,5))
        self.assertFalse(r.baseline(16,4))
        self.assertTrue(r.baseline(20,6))
        self.assertFalse(r.baseline(20,5))

    def test_startup_endpoint(self):
        q = np.zeros((1001,9))
        q[125,3] = .5
        q[126,3] = 1
        self.assertEqual(r.startup(q[:125]),(None,None))
        cm, sustained = r.startup(q)
        self.assertGreater(cm,40)
        self.assertLess(cm,50)
        self.assertFalse(sustained)
        q[121:125,3]=.5
        self.assertTrue(r.startup(q)[1])

    def test_historical(self):
        rows = r.trials(r.HIST,r.HOLD,r.OLD,r.END)
        result = r.summarize(r.HOLD,r.OLD,r.END,rows)
        self.assertEqual((result['walking'],result['strict_walks'],result['excess_flight']),(8,6,2))
        self.assertEqual(result['persistent_toe'],8)
        self.assertEqual(result['rapid_short'],0)
        self.assertAlmostEqual(result['median_startup_max_cm'],2.88175847,places=5)
        self.assertEqual(result['startup_lead'],2)
        shifted=[{**y,'post_speed':2.0} for y in rows]
        c=r.compare(r.HOLD,r.END,rows,shifted)
        self.assertEqual(c['speed_matched'],0)
        self.assertIsNone(c['plan_a_events'])
        shifted[0]['initial_hash']='wrong'
        with self.assertRaisesRegex(ValueError,'paired initial states'):
            r.compare(r.HOLD,r.END,rows,shifted)

    def test_isolated_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fixture(root)
            dest=root/'output'
            path=r.build(plan=root,dest_path=dest,draw=False)
            self.assertIn('R0 did not qualify',path.read_text(encoding='utf-8'))
            def read(name):
                with (dest/f'Phase4E15-{name}.csv').open(newline='',encoding='utf-8') as f:
                    return list(csv.DictReader(f))
            rows, pairs, trails = map(read,['Summary','Pairs','Trials'])
            self.assertEqual((len(rows),len(pairs),len(trails)),(15,4,300))
            self.assertEqual([s['primary_endpoint'] for s in rows].count('True'),1)
            self.assertEqual([s['r0_eligible'] for s in rows[:3]],['False','False','True'])
            self.assertEqual(pairs[0]['speed_matched'],'8')
            self.assertEqual(sum(s['speed_matched']=='' for s in trails),140)
            for row in trails:
                if row['walking']=='False':
                    for k in ['excess_flight','persistent_toe','fast_short','hard_landing']:
                        self.assertEqual(row[k],'')
            t = root/'diagnostics'/r.label(r.PLAN,r.END,r.HOLD)
            t.with_suffix('.npz').write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError,'Trace mismatch'):
                r.trials(root,r.HOLD,r.PLAN,r.END)


if __name__=='__main__':
    unittest.main()
