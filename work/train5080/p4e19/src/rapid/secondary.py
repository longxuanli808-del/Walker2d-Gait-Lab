"""Descriptive toe posture for Rapid. Never alter cadence decisions or on-disk files."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
import heel


def toe_label(row, q, z):
    """A failed gait or insufficient usable stance data is unscored."""
    if not row['gait']:
        return None
    try:
        return heel.inspect(dict(row), q, z)['persistent_toe']
    except ValueError as exc:
        if str(exc) == 'Passing walk lacks three complete usable stances per foot':
            return None
        raise


def _read_trace(score, folder):
    directory = Path(folder) / 'diagnostics'
    for path in (directory, *directory.parents):
        if path.is_symlink() or path.is_junction():
            raise ValueError(f'Unexpected link in diagnostics path: {path}')
    candidates = sorted(directory.glob('*.npz'))
    if not candidates:
        raise FileNotFoundError(f'No diagnostic traces in {directory}')
    for path in candidates:
        if path.is_symlink() or path.is_junction() or not path.is_file():
            raise ValueError(f'Expected a regular trace file: {path}')
        raw = path.read_bytes()
        if sha256(raw).hexdigest() == score['trace_sha256']:
            return raw
    raise ValueError(f'No trace matched the recorded SHA-256 in {directory}')


def attach_toe(score, folder):
    """Add only persistent_toe to eligible in-memory rows of a verified Rapid score."""
    trace = _read_trace(score, folder)
    updates = []
    with np.load(BytesIO(trace), allow_pickle=False) as data:
        for row in score['rows']:
            if not row['gait']:
                continue
            tag = str(row['start'])
            q, z = data['p'+tag], data['f'+tag]
            # Archived poses use float32. The original initial_hash uses float64,
            # so authenticate the exact NPZ bytes instead of rehashing rounded poses.
            updates.append((row, toe_label(row, q, z)))
    # Do not leave a partially enriched score if a later row is invalid.
    for row, label in updates:
        row['persistent_toe'] = label
    return score


def selftest():
    heel.selftest()
    row = dict(gait=True, full=True, symptom=True, fast_short=True)
    q = np.zeros((1001, 9))
    q[:, 1] = 1.21
    z = np.zeros((4000, 5))
    assert toe_label(row, q, z) is None
    assert toe_label(dict(row, gait=False), None, None) is None
    for i in range(5):
        z[600+i*620:700+i*620, 0] = 1.
        z[900+i*620:1000+i*620, 1] = 1.
    assert toe_label(row, q, z) is False and row['symptom']
    q[:, 1] += .10
    assert toe_label(row, q, z) is True and 'persistent_toe' not in row
