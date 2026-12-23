"""Finish the local bundle after the matched controls and viewer pass verification."""
import time,subprocess,sys
from pathlib import Path
def run(*args):
    subprocess.run([sys.executable,'-B','-u',*args],check=True)
if __name__=='__main__':
    end=time.monotonic()+1700
    while time.monotonic()<end:
        job=Path('finish14.log').read_text()
        if 'Traceback' in job:raise RuntimeError('Check collection and resume the remaining postprocessing steps manually.')
        if 'All checks finished.' in job:break
        time.sleep(4)
    else:raise TimeoutError('Check finish14.log')
    run('collect14.py','--verify-only')
    run('figure14.py')
    run('package14.py')
    print('Delivered and independently verified')
