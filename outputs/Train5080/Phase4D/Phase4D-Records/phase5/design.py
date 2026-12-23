"""Reserve disjoint command-exposure and blind-test starts. No model fitting."""
from pathlib import Path
import sys
import speed_task as task
from history import CASES, EVENT, save


def proposal():
    plan = {}
    occupied=set()
    def reserve(start, length):
        ids=list(range(start,start+length))
        if min(ids)<400000 or occupied.intersection(ids):
            raise ValueError("Seed blocks overlap")
        occupied.update(ids)
        return ids
    for n,c in enumerate(CASES):
        case = {}
        for stage,base in (("exposure",410000),("comparison",430000)):
            # Reserve a full 128 consecutive vector-reset seeds per fit.
            fit=[reserve(base+1000*n+300*i,128)[0] for i in (0,1)]
            starts=reserve(base+10000+100*n,20)
            case[stage]=dict(training_seeds=fit,starts=starts,
                             low_first_starts=starts[::2],high_first_starts=starts[1::2])
        case["event"]=EVENT[c]
        plan[c]=case
    return dict(title="Phase 5 proposed comparison settings",status="Design only",
                source="Phase 4D qualified and independently reviewed cases only",
                steps_per_fit=10000000,envs=128,workers=4,optimizer="PPO from scratch",
                commands=task.ORDERS,block_steps=250,warmup_steps=125,
                score_window_steps=25,mae_max_m_s=.15,response_min_m_s=.15,
                editable_bounds=task.LIMITS,cases=plan)


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    out=Path(sys.argv[1]) if len(sys.argv)>1 else root.parents[3]/"outputs"/"Train5080"/"Phase5"
    out.mkdir(parents=True,exist_ok=True)
    save(out/"Proposed-Settings.json",proposal())

