"""Replay a fixed set of archived endpoints on development starts. No policy updates."""
import hashlib
import json
from statistics import median


def source_files(root, here):
    spec = json.loads((here/'source.json').read_bytes())
    assert spec['run'] == 'p4e16' and spec['seed'] == 610001
    assert [(row['stage'], row['steps']) for row in spec['checkpoints']] == [
        ('F1', 2000000), ('F1', 4000000), ('F1', 6000000), ('F1', 8000000), ('F0', 8000000)]
    files = []
    for row in spec['checkpoints']:
        ck = root/'checkpoints'/spec['run']/str(spec['seed'])/row['stage']/f"step-{row['steps']}"
        model, norm = ck.with_suffix('.zip'), ck.with_suffix('.pkl')
        for path, field in ((model,'model'), (norm,'norm')):
            assert not any(p.is_symlink() or p.is_junction() for p in (path, *path.parents))
            if hashlib.sha256(path.read_bytes()).hexdigest() != row[field]:
                raise ValueError(f"Archived {field} changed at {path}")
        files.append((row, str(model), str(norm)))
    return files


def contacts(trace, score):
    """Include partial trials in a separate contact summary, outside the walking score."""
    import numpy as np
    import detector
    rows = []
    with np.load(trace, allow_pickle=False) as data:
        for r in score['rows']:
            key = str(r['start'])
            loads = data['f'+key][:, :2].astype('f8')
            support = np.column_stack([detector.clean(x >= .05, detector.ticks('contact_min_s'))
                                       for x in loads.T])
            # Last 250 ms before termination or timeout, including the final action.
            final = support[-125:]
            last = data['p'+key][-1]
            impulse = loads.sum(axis=0)
            rows.append(dict(start=r['start'], seconds=r['seconds'], early=not r['full'],
                final_height_m=float(last[1]), final_tilt_deg=float(np.rad2deg(last[2])),
                right_impulse_share=float(impulse[0]/impulse.sum()) if impulse.sum()>0 else None,
                right_support=float(support[:,0].mean()), left_support=float(support[:,1].mean()),
                last_250ms_unsupported=float((~final.any(axis=1)).mean())))
    return rows


def med(values):
    return median(values) if values else None


def diagnose(root, here, run):
    import torch
    import gymnasium
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
    from bilateral import PooledStats, TwinPolicy
    from sample import TASK, publish
    from evaluation import STARTS, capture

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    sources = source_files(root, here)
    out = root/'results'/run/'diagnosis'/'Flight'
    assert not any(p.is_symlink() or p.is_junction() for p in (out,*out.parents))
    out.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', source_run='p4e16', seed=610001, starts=list(STARTS),
                  split='diagnostic', rows=[])
    publish(out/'summary.json',report)
    common = None
    for checkpoint, model_file, norm_file in sources:
        stage = checkpoint['stage']
        folder = out/f"{stage}-{checkpoint['steps']}"
        folder.mkdir()
        model = PPO.load(model_file, device='cpu')
        assert isinstance(model.policy, TwinPolicy) and model.num_timesteps == checkpoint['steps']
        digest = hashlib.sha256(b''.join(x.detach().cpu().numpy().tobytes()
                                        for x in model.policy.parameters())).hexdigest()
        assert digest == checkpoint['weights']
        norm = VecNormalize.load(norm_file, DummyVecEnv([lambda: gymnasium.make(TASK)]))
        try:
            assert isinstance(norm.obs_rms, PooledStats) and norm.norm_obs
            norm.training = norm.norm_reward = False
            score = capture(model, norm, stage, report['seed'], checkpoint, folder, historical=True)
        finally:
            norm.close()
        starts = [r['initial_hash'] for r in score['rows']]
        if common is None:
            common = starts
        assert common == starts and len(set(starts)) == 20
        detail = contacts(folder/'trajectories.npz', score)
        publish(folder/'contacts.json',detail)
        early = [r for r in detail if r['early']]
        durations = [r['seconds'] for r in early]
        row = {k:score[k] for k in ('stage','steps','walking','full','strict_walks','unloaded',
                                     'symptom_n','speed','checks','trace_sha256')}
        row.update(early=len(early), early_median_s=med(durations),
                   early_min_s=min(durations, default=None), early_max_s=max(durations, default=None),
                   early_median_final_height_m=med([r['final_height_m'] for r in early]),
                   early_median_end_unsupported=med([r['last_250ms_unsupported'] for r in early]),
                   median_right_support=med([r['right_support'] for r in detail]),
                   median_left_support=med([r['left_support'] for r in detail]))
        report['rows'].append(row)
        publish(out/'summary.json',report)
        print(folder.name,score['walking'],'walks',len(early),'early terminations',flush=True)
    report['status'] = 'done'
    publish(out/'summary.json',report)
