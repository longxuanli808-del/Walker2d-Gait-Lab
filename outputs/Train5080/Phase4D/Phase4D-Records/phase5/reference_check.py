"""Apply proposed speed scoring offline to pre-command calibration trajectories."""
import csv
from pathlib import Path
from statistics import mean
import numpy as np
from speed_task import score
from history import read,digest
root=Path(__file__).resolve().parent
src=root.parents[1]/"p3"/"archive"/"results"/"p3gait01"/"diagnostics"/"s42-B-10M.npz"
doc=read(src.with_suffix(".json"))
if digest(src)!=doc["sha256"]:
    raise ValueError("Calibration archive hash mismatch")
data=[]
with np.load(src,allow_pickle=False) as z:
    for row in doc["episodes"]:
        start=row["start"]
        x=z["p"+str(start)][:,0]
        for order in (0,1):
            s=score(x,order,full=row["full"],walk=False)
            data.append(dict(start=start,first_change_m_s=(1.1,1.5)[order],
                             mae_m_s=s["mae_m_s"],response_m_s=s["response_m_s"],
                             meets_speed=s["meets_speed"]))
out=root.parents[3]/"outputs"/"Train5080"/"Phase5"/"Calibration-Speed-Check.csv"
with out.open("w",newline="",encoding="utf8") as file:
    writer=csv.DictWriter(file,fieldnames=data[0])
    writer.writeheader()
    writer.writerows(data)
print(src.name,doc["sha256"],len(data),mean(x["mae_m_s"] for x in data),
      sum(x["mae_m_s"]<=.15 for x in data),sum(x["meets_speed"] for x in data))

