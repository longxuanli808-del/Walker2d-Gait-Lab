"""Retrieve and verify the latest completed Phase 4C pairs. Never starts training."""
import subprocess
import sys
from fetchc import collect, read, root, res, here
from reportc import build, pack


def sync(offline=False):
    q = read(res/'queue.json') if offline else collect()
    if q['completed']:
        check = subprocess.run([sys.executable,'-B',str(here/'verifyc.py'),str(root)],
                               capture_output=True,text=True)
        print(check.stdout,flush=True)
        if check.returncode:
            raise RuntimeError(check.stderr)
        assert f"Checked {q['completed']} paired summaries. Skipped 0 incomplete bundles." in check.stdout
        build()
        pack()
    else:
        print('No completed pairs to publish yet.')
    if q['status']=='failed':
        log = root/'logs'/res.name/'queue.log'
        if log.is_file():
            print(log.read_bytes()[-1700:].decode(errors='replace'))
        raise RuntimeError(q.get('error','Training queue failed'))
    return q


if __name__=='__main__':
    sync('--offline' in sys.argv)
