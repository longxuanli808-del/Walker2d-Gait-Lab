from pathlib import Path
import json,re
base=Path('../p4e11')
def write(file,src):
    compile(src,file,'exec')
    Path(file).write_text(src)
def fix(s):
    for old,new in [('4E.11','4E.12'),('4E11','4E12'),('p4e11','p4e12'),('4E.10','4E.11'),('p4e10','p4e11'),('report11','report12'),('secondary11','secondary12'),('posture11','posture12'),('collect11','collect12'),('figure11','figure12')]:
        s=s.replace(old,new)
    return s
out=Path('../../../outputs/Train5080/Phase4E12')
raw=Path('src/study.json').read_bytes()
(out/'Protocol.json').write_bytes(raw)
spec=json.loads(raw)
s=fix((base/'collect11.py').read_text())
s=s[:s.index('CHECKPOINT =')]+f"CHECKPOINT = {spec['checkpoint']!r}\n"+s[s.index('LOCK ='):]
for a,b in [('==2817','==4069'),('==703170','==1015690'),('390650','703170'),('1565+i','2817+i'),('v3_sha','v4_sha')]:
    assert a in s
    s=s.replace(a,b)
s=s.replace('for n in previews:', '''require(len(previews)==84, 'Missing or extra preview clips')
        for n in previews:''')
s=s.replace('    require(len(reward_rollouts)==2,',"""    for i,key in enumerate(KEYS):
        for step in STEPS:
            clip = load(d/key/f'clip-{step}.json')
            require(clip['seed']==483000 and clip['fps']==25 and len(clip['frames'])==200, 'Invalid preview')
            if i==1 and step==RESUME:
                require(clip==load(d/KEYS[0]/f'clip-{step}.json'), 'Shared policy preview mismatch')
    require(len(reward_rollouts)==2,""")
write('collect12.py',s)
s=fix((base/'package11.py').read_text())
s=s[:s.index('for name in (\'Joint-')]+s[s.index('for module in [\'report12'): ]
s=s[:s.index('Open report/')]+'''Open report/Phase4E12-Report.md first. This is exploratory recovery from a previously unstable model. The V3 source at +18M passed 13/20 development starts before the new training, below the qualifying minimum of 16. No thresholds were relaxed. Each branch continued from the same saved V3 network, optimizer and normalization statistics from Phase 4E.11. Both reset episodes and random streams to matched seeds. Exact equivalence to uninterrupted training is untested.

H reuses the H reward on the V3 policy. V4 combines changes to startup stability and weight-bearing posture. The study does not include a continued unchanged V3 arm or isolate either change. Training used one seed (47401). Step counts are relative to C at 8M. Both arms continued for another 8M after +18M. Both arms and the shared snapshot were evaluated at 20 fresh starts (540000 to 540019).

'''+s[s.index('## Rebuild the results'):]
s=s[:s.index('- archive/training/')]+'''- archive/training/p4e12/study.json records the experimental design. The earlier detector rules file is for inherited detector settings.
- archive/results/p4e12/diagnostics contains 240 trajectories and their scores. There are nine development sets covering five saved steps and three held-out sets (the shared snapshot and the two endpoints).
- archive/checkpoints/p4e12 contains the shared V3 policy and normalizer at +18M and snapshots at +20M, +22M, +24M and +26M.
- archive/results/p4e12/heel0-47401 is H. The heel1-47401 directory is V4. Both include 84 preview clips starting at 483000, 1,253 metric rows (the restored state and 1,252 further iterations) and a final reload test. The previews illustrate the training trajectory. They are separate from the evaluation trials.
- analysis/Protocol.json reproduces the protocol used on the host.
'''+s[s.index('- SHA256SUMS'):]
write('package12.py',s)
