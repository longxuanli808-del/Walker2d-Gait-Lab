"""Publish the completed 4E.12 replay after the local pose and playback checks."""
from pathlib import Path
import time
from windows_replay12 import publish
f=Path('play12.log')
until=time.monotonic()+660
while time.monotonic()<until:
    if f.is_file() and 'Phase 4E.12 output.' in f.read_text():
        publish()
        break
    time.sleep(3)
else:
    raise RuntimeError('Waiting for completed replay')
