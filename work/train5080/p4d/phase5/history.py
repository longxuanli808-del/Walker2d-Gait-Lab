"""Prepare draft repair histories from a verified Phase 4D archive. No training."""
import hashlib
import json
from pathlib import Path
import sys
from templates import prompts, r1_excerpt

CASES = ("cadence", "impact", "flight")
REWARD_SHA256 = "f7051ceb19818c34240da488b994aa282f0b1038f25bca058dd6f4e021ad17d9"
EVENT = {
    "cadence": "more than five alternating steps per second and median placement below 0.30 m",
    "impact": "a lower empirical 90th percentile of early per-foot landing peaks above 4 body weights",
    "flight": "more than 10% of the scoring interval without effective foot support",
}

def read(path):
    return json.loads(path.read_bytes())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, doc):
    text = doc if isinstance(doc,str) else json.dumps(doc,indent=2,allow_nan=False)+"\n"
    part = path.with_suffix(path.suffix+".part")
    part.write_text(text, encoding="utf8")
    part.replace(path)

def require(value, text):
    if not value:
        raise ValueError(text)

def check_pair(pair):
    require(pair["passed"] is True, "Pair did not pass")
    require(pair["gates"] and all(v is True for v in pair["gates"].values()), "Failed gate")
    for arm in ("R0","R1"):
        a=pair[arm]
        require(a["total"] == 20 and 16 <= a["walking"] <= 20,"Walking gate failed")
    n=pair["matched"]
    require(10<=n<=20 and n==len(set(pair["starts"]))==len(pair["starts"]), "Unmatched starts")
    require(3*n<=10*pair["R0_hits"]<=10*n and 0<=10*pair["R1_hits"]<=n,"Event gate failed")

def rows_for(doc,case):
    require(doc["verdict"].get(case)=="QUALIFIED","No confirmed repair")
    rows=[p for p in doc["results"] if p["case"]==case]
    offset=CASES.index(case)+1
    expected=[("pilot",7300+offset,2000000),("validation",8300+offset,10000000),
              ("validation",9300+offset,10000000)]
    require([(r["stage"],r["seed"],r["steps"]) for r in rows]==expected,
            "Need the specified pilot and both validation fits")
    for pair in rows:
        check_pair(pair)
    return rows

def event(case,x):
    if case=="cadence":
        return x["step_hz"]>5 and x["placement_m"]<.30
    if case=="impact":
        return x["landing_bw"]>4
    return x["unloaded"]>.10

def verify_pair(folder,pair):
    case,seed,steps=pair["case"],pair["seed"],pair["steps"]
    initial,arms=[],[]
    for i in range(2):
        arm=case+str(i)
        key=f"{arm}-{seed}"
        stem=f"s{seed}-{arm}-{steps//1000000}M"
        diag=folder/"diagnostics"
        meta=read(diag/(stem+".json"))
        summary=read(folder/key/"summary.json")
        require(meta["sha256"]==digest(diag/(stem+".npz")), "Trace hash mismatch")
        require(meta["train_seed"]==seed and meta["group"]==arm and meta["steps"]==steps,"Wrong fit")
        require(summary["steps"]==steps and summary["reloaded"] is True,"Unverified endpoint")
        initial.append(summary["initial"])
        raw=read(diag/(stem+".scores.json"))["episodes"]
        idx={x["start"]:x for x in raw}
        first = 310000 + 10000*((seed-7301)//1000)+100*CASES.index(case)
        require(len(idx)==len(raw)==20 and sorted(idx)==sorted(meta["starts"])==list(range(first,first+20)),
                "Bad trial IDs")
        require(sum(x["gait"] for x in raw)==pair[f"R{i}"]["walking"],"Gait count mismatch")
        for x in raw:
            require(x["symptom"] is (event(case,x) if x["gait"] else None), "Event mismatch")
        arms.append(idx)
    require(initial[0]==initial[1] and bool(initial[0]),"Initial policy mismatch")
    a,b=arms
    require(set(a)==set(b) and all(a[k]["initial_hash"]==b[k]["initial_hash"] for k in a),
            "Initial state mismatch")
    matched=[k for k in a if a[k]["gait"] and b[k]["gait"] and
             abs(a[k]["post_speed"]-b[k]["post_speed"])<=.20]
    require(set(matched)==set(pair["starts"]), "Matched set mismatch")
    for i,arm in enumerate(arms):
        require(sum(arm[k]["symptom"] for k in matched)==pair[f"R{i}_hits"],"Event count mismatch")

def history(case,rows,change):
    def counts(i):
        arm=f"R{i}_hits"
        return ", ".join(f"seed {p['seed']} had {p[arm]}/{p['matched']}" for p in rows)
    def walk(p):
        return f"seed {p['seed']} went from {p['R0']['walking']}/20 to {p['R1']['walking']}/20"
    facts={
        "Symptom":f"The target event was {EVENT[case]}.",
        "Evidence":f"The first seed was a 2M-step pilot. Both later seeds used 10M steps. Among matched walking trials at R0, {counts(0)}.",
        "Change":change,
        "Verification":f"At R1, {counts(1)}.",
        "Side effects":f"For walking success across all starts, {', '.join(map(walk,rows))}.",
    }
    return facts

def build(src,out):
    out.mkdir(parents=True,exist_ok=True)
    if not src.exists():
        raise FileNotFoundError(src)
    folder=src.resolve().parent
    require(folder.name.startswith("p4d"),"Expected a Phase 4D archive")
    doc=read(src)
    lock=read(folder/"locked.json")
    code=folder.parents[1]/"training"/folder.name
    require({"gait_reward.py","protocol.py","measures.py"} <= set(lock["files"]),"Missing lock")
    for name,h in lock["files"].items():
        require(Path(name).name==name and digest(code/name)==h, "Source lock mismatch")
    report=dict(run=folder.name,results_sha256=digest(src),source_lock_sha256=digest(folder/"locked.json"),
                phase6_released=False,cases={})
    for case in CASES:
        verdict=doc["verdict"].get(case,"PENDING")
        row=report["cases"][case]=dict(screen=verdict,history=None)
        if verdict!="QUALIFIED":
            continue
        require(lock["files"]["gait_reward.py"]==REWARD_SHA256,"Reward changed. Review change descriptions")
        rows=rows_for(doc,case)
        for pair in rows:
            verify_pair(folder,pair)
        facts=history(case,rows,CHANGES[case])
        directory=out/"Drafts"/folder.name/case
        directory.mkdir(parents=True,exist_ok=True)
        save(directory/"facts.json",facts)
        save(directory/"H.md"," ".join(facts.values())+"\n")
        save(directory/"F.md","\n\n".join("**"+k+"**  "+v for k,v in facts.items())+"\n")
        feedback="\n".join(f"{p['seed']}  {p['R1']['walking']}/20 walks. Mean speed on walks {p['R1']['speed']:.3f} m/s." for p in rows)
        code_excerpt=r1_excerpt((code/"gait_reward.py").read_text(encoding="utf8"),case)
        save(directory/"editor-drafts.json",prompts(code_excerpt,feedback,facts))
        row.update(history=str(directory.relative_to(out)),facts_sha256=digest(directory/"facts.json"),
                   review="Independent visual audit and command-exposure revalidation required")
    save(out/"Eligibility.json",report)
    return report

CHANGES={
    "cadence":"R0 added 0.40 credit per accepted step. R1 removed that addition and scaled base credit by forward placement divided by 0.38 m and time since the previous accepted step divided by 35 control steps. Both multipliers saturate at one.",
    "impact":"R0 carried no early-contact cost. R1 subtracted 0.62 times a capped squared excess load above 1.6 body weights, using a three-tick moving average during the first ten control ticks after each qualifying contact.",
    "flight":"R0 weighted the airborne cost by 0.20. R1 raised its weight to 1.30.",
}

if __name__=="__main__":
    print(json.dumps(build(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))

