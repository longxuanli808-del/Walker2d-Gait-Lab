"""Check the plot's handling of omitted trials and cells without a denominator."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,csv
root=Path(__file__).resolve().parent
with TemporaryDirectory(dir=root) as workspace:
    p=Path(workspace)
    with (p/'Phase4E10-Episodes.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['split','arm','added_steps','start','gait','symptom','fast_short','heel_cm'])
        for split,nbase,steps in [('held',510000,[0,2,10]),('development',481000,[0,2,4,6,8,10])]:
            for step in steps:
                for arm in (['U','H'] if step else ['Source']):
                    for k in range(20):
                        ok=(k!=4 and (arm!='H' or step!=4))
                        w.writerow([split,arm,step*10**6,nbase+k,ok,k%2==0 if ok else '',k%3==0 if ok else '',(k+1) if ok else ''])
    subprocess.run([sys.executable,'-B',str(root/'figure10.py'),str(p)],cwd=root,check=True)
    assert (p/'Phase4E10-Figure.pdf').read_bytes().startswith(b'%PDF')
    assert (p/'Phase4E10-Figure.png').read_bytes()[1:4]==b'PNG'
print('Temporary rendering fixtures passed.')
