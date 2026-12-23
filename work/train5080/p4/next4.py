"""One incremental sync, validation and report refresh. Never starts a training job."""
import sys,subprocess,time,json
from fetch4 import collect,read,res,here,root
from report4 import build,pack
def sync():
    n=read(res/'queue.json')['completed'] if (res/'queue.json').is_file() else 0
    q=collect()
    if q['status']=='failed':
        print((root/'logs'/res.name/'queue.log').read_bytes()[-1700:].decode(errors='replace'))
        raise RuntimeError(q.get('error'))
    if q['completed'] and q['completed']>=n:
        if len(read(res/'results.json')['results'])!=q['completed']:
            time.sleep(2)
            q=collect()
        check=subprocess.run([sys.executable,'-B',str(here/'verify4.py'),str(root)],capture_output=True,text=True)
        print(check.stdout,flush=True)
        if check.returncode:raise RuntimeError(check.stderr)
        assert 'Checked %d paired summaries. Skipped 0 incomplete bundles.'%q['completed'] in check.stdout
        build()
        pack()
if __name__=='__main__':sync()
