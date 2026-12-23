"""Local report tests. Every file generated during testing lives in a temporary directory."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import report12 as report


def sample(offset, walk=True, fast=False, toe=True, speed=1.32):
    result = dict.fromkeys(report.MEASURES, 1.0)
    result.update(start=offset,initial_hash=str(offset),gait=walk,fast_short=fast,
                  symptom=toe if walk else None,post_speed=speed,hard_landing=False)
    return result


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


class TestReports(unittest.TestCase):
    def test_thresholds_and_recurrence(self):
        base = [sample(i,fast=i==0,toe=i<6) for i in range(20)]
        ctrl = [sample(i,toe=i!=0,fast=i in [0,1]) for i in range(20)]
        test = [sample(i,fast=i in [0,1,10],toe=i in [2,3]) for i in range(20)]
        p = report.pairs('held','V4',report.END,base,test)
        self.assertTrue(p['screen_pass'])
        self.assertEqual((p['matches'],p['fast_eligible'],p['fast_return']),(20,19,2))
        self.assertEqual((p['toe_cleared_fast_eligible'],p['fast_return_after_toe_clear']),(3,1))
        test[4].update(symptom=True)
        self.assertFalse(report.pairs('held','V4',report.END,base,test)['screen_pass'])
        test[4].update(symptom=False,hard_landing=True)
        self.assertFalse(report.pairs('held','V4',report.END,base,test)['screen_pass'])
        ctrl[18].update(gait=False)
        ctrl[17].update(post_speed=1.49)
        test[17].update(post_speed=1.16)
        tri = report.triples('held',report.END,base,ctrl,test)
        self.assertEqual((tri['matches'],tri['V4_return_after_correction'],tri['V4_new_hard']),(18,1,1))
        direct = report.pairs('held','V4',report.END,ctrl,test,'H',report.END)
        self.assertIsNone(direct['fast_eligible'])
        for item in test:
            item.update(gait=False,symptom=None)
        p=report.pairs('held','V4',report.END,base,test)
        self.assertEqual(p['matches'],0)
        self.assertIsNone(p['screen_pass'])
        self.assertIsNone(p['fast_return_after_toe_clear'])
        lines=[]
        report.endpoint(lines,[p],[report.triples('held',report.END,base,ctrl,test)])
        self.assertIn('cannot be assessed',' '.join(lines))
        test[6]['initial_hash']='bad'
        with self.assertRaises(ValueError):
            report.triples('held',report.END,base,ctrl,test)
        with self.assertRaises(ValueError):
            report.pairs('held','V4',report.END,base,test)

    def test_low_source_gates(self):
        source=[sample(i,walk=i<14,toe=True) for i in range(20)]
        test=[sample(i,toe=False) for i in range(20)]
        pair=report.pairs('held','V4',report.END,source,test)
        self.assertFalse(pair['screen_pass'])
        self.assertIn('fewer than 16 source walks', pair['decision'])
        self.assertEqual((pair['matches'],pair['walk_gain'],pair['walk_loss']),(14,6,0))
        lines=[]
        report.endpoint(lines,[pair],[])
        self.assertIn('cannot qualify', ' '.join(lines))
        for i in [0,1,2]:
            test[i].update(gait=False)
        test[3].update(post_speed=2.)
        pair=report.pairs('held','V4',report.END,source,test)
        self.assertEqual((pair['matches'],pair['walk_gain'],pair['walk_loss']),(10,6,3))
        self.assertFalse(pair['screen_pass'])

    def test_incomplete_coverage(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            write(root/'queue.json',dict(status='done'))
            with self.assertRaises(ValueError):
                report.build(root,root/'out')
            write(root/'queue.json',dict(status='training'))
            report.build(root,root/'out')
            self.assertIn('Awaiting',(root/'out'/'Phase4E12-Report.md').read_text())
        self.assertEqual(report.SPLITS['held'][0],540000)
        self.assertEqual(report.DEVELOPMENT,(18_000_000,20_000_000,22_000_000,24_000_000,26_000_000))
        self.assertEqual(report.N_SETS,12)

    def test_fixture(self):
        # 4E.11 is the sole source of example poses for this temporary wired test.
        # Keep real identifiers and edit only temporary scripts to use the earlier starts.
        here=Path(__file__).resolve().parent
        prev=here.parent/'p4e11'/'archive'/'results'/'p4e11'
        if not prev.is_dir():
            self.skipTest('No previous study fixture available')
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            output=root/'reports'
            fixtures=root/'examples'
            for script in ['report12','posture12','figure12','secondary12']:
                source=(here/(script+'.py')).read_text()
                (root/(script+'.py')).write_text(source.replace('540000','530000').replace('540019','530019'))
            shutil.copytree(here.parent/'p4e11'/'src',root/'src',ignore=shutil.ignore_patterns('__pycache__'))
            write(fixtures/'queue.json',dict(status='done'))
            traces=fixtures/'diagnostics'
            traces.mkdir()
            for split,(_,steps) in report.SPLITS.items():
                for step in steps:
                    for arm in report.variants(step):
                        index=int(arm=='V4')
                        old_index=1 if step==report.RESUME else index
                        old_step=report.RESUME if step==report.RESUME else step-8_000_000
                        suffix='-hold' if split=='held' else ''
                        old=f's47401-heel{old_index}-{old_step}S{suffix}'
                        new=f's47401-heel{index}-{step}S{suffix}'
                        previous=prev/'diagnostics'
                        shutil.copyfile(previous/(old+'.npz'),traces/(new+'.npz'))
                        for ext in ['.json','.scores.json']:
                            doc=json.loads((previous/(old+ext)).read_bytes())
                            doc['label']=new
                            write(traces/(new+ext),doc)
            for arm in [0,1]:
                key=f'heel{arm}-47401'
                (fixtures/key).mkdir()
                with (fixtures/key/'metrics.jsonl').open('w') as out:
                    for row in (prev/key/'metrics.jsonl').read_bytes().splitlines():
                        data=json.loads(row)
                        data['steps']+=8_000_000
                        if 'two_cm_count' in data:
                            data['stage_count']=data['two_cm_count']
                            data.update(startup_adjustment=.11*arm,posture_credit=.25*arm*data['heel_reward'])
                        print(json.dumps(data),file=out)
            def run(*args):
                job=subprocess.run([sys.executable,'-B',*args],cwd=root,text=True,capture_output=True,timeout=60)
                self.assertEqual(job.returncode,0,job.stdout[-500:]+job.stderr[-1500:])
            script='import secondary12,posture12,report12; from pathlib import Path; '
            script+="a,b=Path('examples'),Path('reports'); "
            script+='report12.build(a,b); secondary12.build(a,b); posture12.build(a,b)'
            run('-c',script)
            run('figure12.py',str(output))
            for ext in ['png','pdf']:
                self.assertGreater((output/('Phase4E12-Figure.'+ext)).stat().st_size,5000)
            data={}
            for suffix,count in [('Triples',5),('Training',8),('Summary',12),('Episodes',240),('Pairs',15),('Checks',12)]:
                with (output/f'Phase4E12-{suffix}.csv').open() as file:
                    data[suffix]=list(csv.DictReader(file))
                    self.assertEqual(len(data[suffix]),count)
            for f in output.glob('*.md'):
                widths=[]
                for line in f.read_text().splitlines():
                    if line.startswith('|'):
                        widths.append(line.count('|'))
                        self.assertEqual(widths[0],widths[-1],line)
                    else:
                        widths=[]
            report_text=(output/'Phase4E12-Report.md').read_text()
            self.assertIn('V3 passed 13/20',report_text)
            self.assertIn('14/20',report_text)
            self.assertIn('1.080–1.448',report_text)
            self.assertIn('fewer than 16 source walks',report_text)
            self.assertEqual(data['Pairs'][0]['walk_gain'],'4')
            self.assertEqual(data['Pairs'][0]['walk_loss'],'0')
            self.assertEqual(data['Pairs'][2]['walk_gain'],'0')
            self.assertEqual(data['Pairs'][2]['walk_loss'],'4')
            self.assertIn('Knee angle magnitude',(output/'Secondary-Gait-Measures.md').read_text())
            self.assertTrue(all(r['heel_threshold_cm']=='2' for r in data['Training']))

if __name__=='__main__':
    unittest.main()
