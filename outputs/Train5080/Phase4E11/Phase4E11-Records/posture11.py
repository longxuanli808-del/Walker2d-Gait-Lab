"""Supplement to the pretraining diagnosis. Raw arrays only. No change to outcome gates."""
from pathlib import Path
from statistics import median
import json
import numpy as np
import report11
import secondary11
from secondary11 import heel

def quantify(path,rows):
    counts=np.zeros((2,2),dtype=np.int64)
    lower_bound=[]
    true_level=[]
    low_z=[]
    walks=0
    with np.load(path,allow_pickle=False) as arrays:
        for row in rows:
            if not row['gait']:continue
            walks+=1
            k=str(row['start'])
            q=arrays['p'+k][:-1].astype('f8')
            f=arrays['f'+k][:,:2].astype('f8')
            height,_=heel._geometry(q)
            bound=q[:,1]-1.21
            assert np.all(height>=bound[:,None]-1e-8)
            load=f[::4]>=.05
            hit=load & (height<=.02)
            for j,part in enumerate([slice(None,125),slice(125,None)]):
                x=hit[part]
                counts[j]+=[(x[1:]&x[:-1]).sum(),load[part].sum()]
            low_z.extend((q[125:,1][load[125:].any(axis=1)]*100).tolist())
            for side in [0,1]:
                a=heel._stance_levels(f[500:,side],height[125:,side])
                b=heel._stance_levels(f[500:,side],bound[125:])
                assert len(a)==len(b)==row['stances_'+('r','l')[side]]
                assert np.all(a>=b-1e-8)
                true_level.extend((a*100).tolist())
                lower_bound.extend((b*100).tolist())
    count=len(true_level)
    possible=sum(x<=2. for x in lower_bound)
    low=sum(x<=2. for x in true_level)
    assert 0<=low<=possible<=count
    return [f'{walks}/20',*[f'{a:,}/{b:,}' if b else '—' for a,b in counts],
          f'{min(low_z):.2f}' if low_z else '—',
          str(count),str(count-possible),str(possible-low),str(low),
          f'{min(true_level):.2f} / {median(true_level):.2f}' if count else '—']

def build(folder,dest):
    lines=['# How torso height limits heel lowering','',
       'Phase 4E.11 · Supplementary analysis of completed walking trials','',
       'The foot model allows a simple check. Even with the leg vertical, the lowest heel height is the torso reference height minus 121 cm. The heel cannot be within 2 cm of the floor unless the reference point is at most 123 cm high. This is a geometric bound. It assumes no change to the observed torso height.','',
       '## Three possible outcomes in a complete stance','',
       '1. **Too high.** At the observed torso heights, even a straight vertical leg could not bring the heel to 2 cm for two consecutive loaded samples.',
       '2. **Height allowed.** The height bound allowed a low pair, but the joint posture did not produce one.',
       '3. **Lowered.** The observed heel reached 2 cm or lower on both samples of a loaded pair.','',
       'The three columns sum to all usable stances. A stance has at least one pair of consecutive samples loaded to 5% body weight or more. Joint and balance limits may prevent reaching the geometric bound. The screen for the whole walk still considers each foot separately.','',
       'The early and later columns count the loaded foot samples ending low pairs divided by all loaded foot samples. The first second is excluded from formal scoring. A pair cannot straddle the boundary in this timing check. The torso minimum and stance results cover seconds 1–8. Each row uses only passing walks at that checkpoint.']
    for split,(_,steps) in report11.SPLITS.items():
        lines.extend(['','## '+('Held-out trials' if split=='held' else 'Development trials'),'',
               '| Model | Walks | First second | Next 7 seconds | Lowest loaded torso (cm) | Stances | Too high | Height allowed | Lowered | Lowest / median sustained heel (cm) |',
               '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for step in steps:
            for arm in report11.variants(step):
                tag=f"s47401-heel{int(arm=='V3')}-{step}S"+('-hold' if split=='held' else '')
                rows=report11.trials(folder,split,arm,step)
                fields=quantify(folder/'diagnostics'/(tag+'.npz'),rows)
                lines.append(f"| {arm} +{step//1000000}M | "+' | '.join(fields)+' |')
    lines.extend(['','## First 1,000 ticks of training','',
                  'Both groups trained in 128 parallel environments. Each of the first 20 updates captured 50 ticks per environment. This table uses the final physics substep as in training. The evaluation tables above use the first substep. The numbers describe different sampling times and action sequences. They cannot be used interchangeably.','',
                  '| Arm | Ticks 1–100 | Ticks 101–150 | Ticks 151–1,000 | Early terminations |',
                  '|---|---:|---:|---:|---:|'])
    for i,arm in enumerate(['H','V3']):
        steps=[json.loads(x) for x in (folder/f'heel{i}-47401'/'metrics.jsonl').read_bytes().splitlines()[1:21]]
        assert [x['steps'] for x in steps]==list(range(10006400,10128001,6400))
        parts=[]
        for group in [steps[:2],steps[2:3],steps[3:]]:
            num,den=[sum(r[k] for r in group) for k in ('two_cm_count','load_count')]
            parts.append(f'{num:,}/{den:,}' if den else '—')
        lines.append('| '+arm+' | '+' | '.join(parts)+f" | {steps[-1]['falls']} |")
    lines+=['','These checks describe posture at the observed checkpoints. They do not identify which component of the staged reward caused a change.','']
    report11.write(dest/'Phase4E11-Posture.md','\n'.join(lines))
