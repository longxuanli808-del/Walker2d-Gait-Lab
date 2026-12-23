"""Synthetic unit tests. No test fixtures may become scientific records."""
import copy
import unittest
import tempfile
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import speed_task as task
import design
import templates
import history

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE/"src" if (BASE/"src").is_dir() else BASE/"training"/"p4d01"


class Commands(unittest.TestCase):
    def test_schedule_alignment(self):
        for i,order in enumerate(task.ORDERS):
            self.assertEqual([task.target(k,i) for k in (0,249,250,499,500,749,750,999)],
                             [v for v in order for _ in range(2)])
            x = [0.]
            for t in range(1000):
                x.append(x[-1]+task.target(t,i)/125)
            result=task.score(x,i,full=True,walk=True)
            self.assertTrue(result["succeeds"])
            self.assertAlmostEqual(result["mae_m_s"],0.)
            self.assertAlmostEqual(result["response_m_s"],.4)
            self.assertFalse(task.score(x,i,full=True,walk=False)["succeeds"])
            self.assertIsNone(task.score(x[:200],i,full=False,walk=False)["mae_m_s"])

    def test_fixed_speed_is_not_command_following(self):
        result=task.score([1.3*i/125 for i in range(1001)],0,full=True,walk=True)
        self.assertAlmostEqual(result["mae_m_s"],4*.2/7)
        self.assertAlmostEqual(result["response_m_s"],0.)
        self.assertFalse(result["meets_speed"])
        self.assertRaises(ValueError,task.score,[0.]*1000,0,full=True,walk=True)

    def test_edits(self):
        self.assertEqual(task.validate(task.U),task.U)
        for bad in [dict(task.U,action=1),{},dict(task.U,speed_weight=True),
                    dict(task.U,speed_weight=4.01),dict(task.U,motion_weight=float("nan")),
                    dict(task.U,motion_weight=-.1)]:
            self.assertRaises(ValueError,task.validate,bad)

    def test_seed_blocks(self):
        settings=design.proposal()
        groups=settings["cases"]["cadence"]["comparison"]
        self.assertEqual(len(groups["starts"]),20)
        self.assertTrue(set(groups["low_first_starts"]).isdisjoint(groups["high_first_starts"]))
        private,blind=templates.blind_plan(groups["training_seeds"],groups["starts"])
        self.assertEqual({r["fit_id"] for r in private},{r["fit_id"] for r in blind})
        self.assertEqual(len({r["fit_id"] for r in private}),8)
        self.assertTrue(all(set(r)=={"fit_id","starts"} for r in blind))


class Eligibility(unittest.TestCase):
    def setUp(self):
        self.doc=dict(verdict={"impact":"QUALIFIED"},results=[])
        for seed in (7302,8302,9302):
            pilot=seed==7302
            self.doc["results"].append(dict(
                case="impact",stage="pilot" if pilot else "validation",seed=seed,
                steps=2000000 if pilot else 10000000,matched=10,starts=list(range(10)),
                R0_hits=3,R1_hits=1,R0=dict(total=20,walking=16),R1=dict(total=20,walking=16),
                gates=dict(R0_walk=True,R1_walk=True,matched=True,observed=True,resolved=True),
                passed=True))

    def test_reject_unqualified(self):
        for key in ("PENDING","NOT QUALIFIED"):
            d=copy.deepcopy(self.doc)
            d["verdict"]["impact"]=key
            self.assertRaises(ValueError,history.rows_for,d,"impact")
        self.doc["results"].pop()
        self.assertRaises(ValueError,history.rows_for,self.doc,"impact")

    def test_reject_false_pass_and_duplicate(self):
        for data in (dict(R0_hits=2),dict(R1_hits=2),dict(matched=9),dict(starts=[1]*10),
                     dict(seed=8302),dict(passed=False),dict(gates=dict(walking=False)),
                     dict(R0=dict(total=20,walking=15)),dict(R1=dict(total=20,walking=0))):
            d=copy.deepcopy(self.doc)
            d["results"][-1].update(data)
            self.assertRaises(ValueError,history.rows_for,d,"impact")

    def test_predicates(self):
        self.assertFalse(history.event("cadence",dict(step_hz=6.,placement_m=.31)))
        self.assertTrue(history.event("cadence",dict(step_hz=6.,placement_m=.23)))
        self.assertFalse(history.event("impact",dict(landing_bw=4.)))
        self.assertFalse(history.event("flight",dict(unloaded=.1)))

    def test_facts_match(self):
        rows=history.rows_for(self.doc,"impact")
        facts=history.history("impact",rows,"Synthetic fixture only.")
        prompts=templates.prompts("fixture","fixture",facts)
        self.assertIsNone(prompts["U"])
        for sentence in facts.values():
            self.assertEqual(prompts["H"].count(sentence),1)
            self.assertEqual(prompts["F"].count(sentence),1)
            self.assertNotIn(sentence,prompts["C"])
        self.assertTrue(all(prompts[i].startswith(prompts["C"]) for i in "HF"))

    def test_source_and_blinding(self):
        src=SOURCE/"gait_reward.py"
        self.assertEqual(history.REWARD_SHA256,history.digest(src))
        for case in history.CASES:
            excerpt=templates.r1_excerpt(src.read_text(),case)
            compile(excerpt,"<excerpt>","exec")
            self.assertNotIn("self.fixed",excerpt)
            self.assertNotIn("self.case",excerpt)
            self.assertNotIn("credit += 0.4",excerpt)
            self.assertEqual("early_contact_cost" in excerpt,case=="impact")

    def test_cli_temp_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/"results"/"p4dFixture"
            diag=folder/"diagnostics"
            diag.mkdir(parents=True)
            code=root/"training"/"p4dFixture"
            code.mkdir(parents=True)
            original=SOURCE
            hashes={}
            for file in ("gait_reward.py","protocol.py","measures.py"):
                (code/file).write_bytes((original/file).read_bytes())
                hashes[file]=history.digest(code/file)
            save=history.save
            save(folder/"locked.json",dict(files=hashes))
            results=folder/"results.json"
            save(results,dict(verdict={"impact":"PENDING"},results=[]))
            out=root/"phase5"
            self.assertFalse(history.build(results,out)["phase6_released"])
            self.assertFalse((out/"Drafts").exists())
            for i,p in enumerate(self.doc["results"]):
                ids=list(range(310100+i*10000,310120+i*10000))
                p["starts"]=ids[:10]
                for arm in (0,1):
                    a="impact"+str(arm)
                    p[f"R{arm}"]["speed"]=1.3
                    dest=folder/f"{a}-{p['seed']}"
                    dest.mkdir()
                    save(dest/"summary.json",dict(steps=p["steps"],reloaded=True,initial="synthetic"))
                    name=f"s{p['seed']}-{a}-{p['steps']//1000000}M"
                    trace=diag/(name+".npz")
                    # Dummy bytes only exercise hashing. Never deploy these fixtures.
                    trace.write_bytes(b"synthetic")
                    save(diag/(name+".json"),dict(starts=ids,sha256=history.digest(trace),
                         train_seed=p["seed"],steps=p["steps"],group=a))
                    rows=[]
                    for j,start in enumerate(ids):
                        hit=j<p[f"R{arm}_hits"]
                        rows.append(dict(start=start,gait=j<16,initial_hash=str(start),
                            landing_bw=5 if hit else 2,symptom=hit if j<16 else None,
                            post_speed=1.3 if j<10 else 1.1+arm*.4))
                    save(diag/(name+".scores.json"),dict(episodes=rows))
            save(results,self.doc)
            report=history.build(results,out)
            self.assertFalse(report["phase6_released"])
            path=out/report["cases"]["impact"]["history"]
            self.assertTrue((path/"editor-drafts.json").exists())
            trace.write_bytes(b"changed")
            self.assertRaises(ValueError,history.build,results,out)


if __name__=="__main__":
    unittest.main(verbosity=2)

