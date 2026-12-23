"""Collect one prespecified common-start evaluation only after training closes."""
from pathlib import Path
from urllib.request import urlopen
import sys,json,time,subprocess
p=Path(__file__).resolve().parent
for _ in range(220):
    status=json.load(urlopen('http://127.0.0.1:8774/status.json',timeout=4))
    q=status['queue']
    assert status['run']=='p4e05' and q['status']!='failed'
    if q['status']=='done':
        assert q['completed']==2
        break
    time.sleep(4)
else:raise ValueError('Queue is still running')
subprocess.run([sys.executable,'-B',str(p/'posthoc.py')],cwd=p,check=True)
for _ in range(65):
    if (p/'fetched-p4e05-2.json').is_file():break
    time.sleep(2)
subprocess.run([sys.executable,'-B',str(p/'compare_checkpoints.py')],cwd=p,check=True)
