"""Evaluate one frozen endpoint, or independently verify anonymous trajectories."""
import hashlib
import json
import os
from pathlib import Path
import sys

for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'results/p6rapidef'
SRC = ROOT / 'training/p67confirm'
sys.path.insert(0, str(SRC))
# Immutable allowlist from the preceding check. The scorer never reads treatment metadata.
PINS = {
    "base_reward.py": "70f83a8d76e860a586006b863d0640e681d6bdabf429340288c15fcff10c0a5e",
    "bilateral.py": "07782af227a2a71c8568be1ee23240750ccb789fb8c4d53d9c826cf3a8869136",
    "command_net.py": "5bf656e50c78a91b2f7182855dbf3c05079e8e26d6a8275cf135a6fa27c8fdb0",
    "detector.py": "101a2d429fd1a41acc191e5b0d1c6ad41badc0940d210b2a01ab1481f4c533c2",
    "evaluate5.py": "fb3e654c104db78960f5fba412a6603bf3c59a1e775751e0e90666cc549eff0f",
    "flight_eval.py": "28cac0889a7c22900dab249f747fa34a246e23ad8cb62e280550c6d1c8109bb4",
    "gait_reward.py": "c88e7d4a34068193e8f249d5e8512141a51d898c7c63bb31fabe8f69857936f3",
    "heel.py": "d4b9c275013f74c69c0743a1b3015ccb4822d27dbb4e0a1c1545f272360d7837",
    "initialize.py": "ce3f58655bad239cae3cf525240cc927f90e28efad493fef1115c7c719957d92",
    "measures.py": "ba1761ca112192a02e913f8d105e4eb5ce106c6813395e27d0382e9d2201c220",
    "placement.py": "c006478d134b3fe80ca2cf1d5f696861a83077395b7930d8d44f8c302491a455",
    "ramp_reward.py": "57a7bc1d9e59ced44a5f7a2eb23ff9fa672a1bad30d81cdbbe3dfc6b42ec7ba6",
    "rapid_eval.py": "3522ec02f4054e4565e29c3ee63dc5f52322640ed7023052ca13cf04a17685be",
    "sample.py": "b6133be7120ddeef2a98bca8afd63bfdfad5c821e150cdf7993c159a9eedf714",
    "sensors.py": "2bbcef88896dd2e4d7791b595d0358f8dd4b3b1e1c7537c8fc8a054d66fab846",
    "speed_task.py": "6a9891e7887f16175787ec36de1e9e3f1fa0c056167da85dbdd062a7eba9172d",
    "stride.py": "dbeab192f6d5a3dc4b41e709cadec052f13aee99d0c040478d472e91706ba18e",
    "toe_eval.py": "6d0c931ed890f633fcb3658986ec195c5e0730decc16137e903cd1f7eed2c0a4",
    "toe_reward.py": "5a7d898b6cdade4cfa3451529b0b035df246fb186c63baeabacff2cb38741e01",
    "v3.py": "9c4d2f98a8b832e3eae9ff9e1a5a744fcf57245f35ae1327d026f12364bb1829"
}


def safe(path):
    assert path.is_relative_to(ROOT) and '..' not in path.parts
    assert not any(p.is_symlink() or p.is_junction() for p in (path, *path.parents))
    return path


def sha(path):
    return hashlib.sha256(safe(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(safe(path).read_bytes())


def check_source():
    for name, digest in PINS.items():
        assert sha(SRC/name) == digest, name


def assess(key, dest, swap):
    manifest = read(HERE/'manifest.json')
    for name in ('assess.py', 'plan.json'):
        assert sha(HERE/name) == manifest[name]
    task = read(HERE/'plan.json')['jobs'][key]
    track, starts, gain = task['track'], task['starts'], task['gain']
    assert len(starts) == len(set(starts)) == 20
    assert track == 'Rapid' and gain == 1.25 and task['seed'] == 710002
    if swap: starts = [starts[i ^ 1] for i in range(20)]
    source = OUT/key
    state = read(source/'state.json')
    config = read(source/'config.json')
    ck = read(source/'checkpoints.json')[-1]
    assert state['status'] == 'done' and state['checkpoint_verified'] and state['matched_start']
    assert ck == read(source/'summary.json')['checkpoint'] and ck['steps'] == task['total'] == 2_000_000
    assert config['group'] == key and config['track'] == track and config['seed'] == task['seed']
    assert config['plan'] == manifest['plan.json'] and config['manifest'] == sha(HERE/'manifest.json')
    assert config['adjustment']['eval_command_gain'] == gain
    base = ROOT/'checkpoints/p6rapidef'/key/('step-'+str(ck['steps']))
    assert sha(base.with_suffix('.zip')) == ck['model'] and sha(base.with_suffix('.pkl')) == ck['norm']

    import gymnasium as gym
    import numpy as np
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
    import speed_task
    from command_net import PooledStats
    from initialize import adam_count
    from sample import TASK
    from evaluate5 import evaluate

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_grad_enabled(False)
    net = PPO.load(str(base.with_suffix('.zip')), device='cpu')
    wrapper = DummyVecEnv([lambda: speed_task.wrap(gym.make(TASK), speed_task.U)])
    norm = VecNormalize.load(str(base.with_suffix('.pkl')), wrapper)

    def fingerprint():
        weights = hashlib.sha256(b''.join(p.detach().cpu().numpy().tobytes()
                                          for p in net.policy.parameters())).hexdigest()
        assert weights == ck['weights']
        stats = hashlib.sha256(b''.join(np.asarray(getattr(r, k)).tobytes()
                               for r in (norm.obs_rms, norm.ret_rms)
                               for k in ('mean', 'var', 'count'))).hexdigest()
        return stats, adam_count(net)

    class Gain:
        training = norm_reward = False

        def normalize_obs(self, obs):
            y = norm.normalize_obs(obs)
            if gain != 1. and np.any(obs[..., 17] != speed_task.REFERENCE):
                center = obs.copy()
                center[..., 17] = speed_task.REFERENCE
                y[..., 17] += (gain - 1.) * (y[..., 17] - norm.normalize_obs(center)[..., 17])
            return y

    try:
        assert net.seed == task['seed'] and net.num_timesteps == 10_000_000 + ck['steps']
        assert isinstance(norm.obs_rms, PooledStats) and norm.norm_obs
        norm.training = norm.norm_reward = False
        before = fingerprint()
        dest.mkdir(parents=True, exist_ok=False)
        score = evaluate(net, Gain(), track, starts, dest, commands=True)
        assert before == fingerprint() and score['starts'] == starts and score['track'] == track
        assert [r['start'] for r in score['rows']] == starts
        assert score['trace_sha256'] == sha(dest/'trajectories.npz')
    finally:
        norm.close()


def verify(track, dest):
    from evaluate5 import rescore
    assert track == 'Rapid'
    for name in ('trajectories.json', 'trajectories.npz', 'score.json'):
        safe(dest/name)
    data = rescore(dest)
    assert read(dest/'score.json') == json.loads(json.dumps(data, allow_nan=False))
    assert data['track'] == track and data['commands'] is True
    rows = data['rows']
    hashes = [r['initial_hash'] for r in rows]
    assert len(set(hashes)) == len(rows) == 20
    for i, r in enumerate(rows):
        assert r['order'] == i % 2 and r['start'] == data['starts'][i]
        valid = bool(r['gait'] and r['mae_m_s'] <= .15 and r['response_m_s'] >= .15)
        assert r['tracking'] == valid and r['joint'] == (valid and r['symptom'] is False)
    n, events = data['walking'], data['symptom_n']
    if n < 16 or data['unscored']:
        decision = 'unassessable'
    elif 10*events <= n:
        decision = 'maintained'
    elif 10*events >= 3*n:
        decision = 'recurrent'
    else:
        decision = 'ambiguous'
    result = {k: data[k] for k in ('walking', 'tracking', 'joint', 'symptom_n', 'unscored',
              'response_m_s', 'mae_m_s', 'falls', 'trace_sha256', 'starts')}
    result.update(passed=bool(decision == 'maintained' and data['joint'] >= 16),
                  decision=decision, initial_hashes=hashes, score_hash=sha(dest/'score.json'))
    check_source()
    with safe(dest/'verified.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, allow_nan=False, indent=2)


if __name__ == '__main__':
    if not __debug__ or HERE != Path('./training/p6rapidef'):
        raise RuntimeError('Unexpected runtime')
    swap = sys.argv[1:2] == ['--swap']
    if swap: sys.argv.pop(1)
    blind = sys.argv[1:2] == ['--rescore']
    if blind:
        key, track = sys.argv[2:]
    else:
        key, = sys.argv[1:]
    assert key in ('Rapid-E', 'Rapid-F')
    check_source()
    dest = safe(OUT/('swapped' if swap else 'blind')/key)
    if blind:
        verify(track, dest)
    else:
        assess(key, dest, swap)
        check_source()
