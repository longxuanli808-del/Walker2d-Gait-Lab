"""Run local checks and reports when the live reader sees the training queue finish."""
import json, subprocess, time, sys
from pathlib import Path
cwd = Path(__file__).resolve().parent
status = cwd.parents[2]/'outputs/Train5080/Phase4E10/Viewer/cache-p4e10/status.json'
last = None
while True:
    data = json.loads(status.read_bytes())
    assert data['run']=='p4e10'
    q = data['queue']
    state = (q['status'], q['completed'], len(data['results'].get('heldout', {})))
    jobs = data['pairs'][0]['jobs']
    if state!=last:
        print(q['time'], state, q['history'][-1], [(j.get('status'),j.get('steps')) for j in jobs],flush=True)
        last = state
    if q['status']=='failed' or any(j.get('status')=='failed' for j in jobs):
        raise RuntimeError(q.get('error','Training interrupted'))
    if q['status']=='done':
        break
    if time.time()-status.stat().st_mtime > 240:
        raise RuntimeError('Viewer heartbeat overdue. Training may be running.')
    time.sleep(4)
for name in ['collect10.py','package10.py']:
    print(time.asctime(),name,flush=True)
    with (cwd/(name+'.log')).open('ab') as f:
        result=subprocess.run([sys.executable,'-B','-u',name],cwd=cwd,stdout=f,stderr=subprocess.STDOUT)
    print((cwd/(name+'.log')).read_text()[-550:],flush=True)
    result.check_returncode()
