from pathlib import Path
import json,hashlib
origin={}
for case,src,key in [('cadence','p4e5','cadence0-47401'),('flight','p4e3','cadence1-37401')]:
    run='p4e0'+src[-1]
    loc=Path('..')/src/'archive/results'/run/key
    raw=lambda f:json.loads((loc/f).read_bytes())
    cfg=raw('config.json')
    origin[case]=dict(source=run,key=key,initial=raw('summary.json')['initial'],checkpoint=raw('checkpoints.json')[-1],
        config_sha=hashlib.sha256((loc/'config.json').read_bytes()).hexdigest(),reward_sha=cfg['files']['gait_reward.py'])
doc=dict(study='p4e06',phase='4 only',role='Single-seed development pilots. Every case needs a walking baseline, a paired reward repair and later independent validation. No additional seeds, language-model edit, recurrence study or later stage in this run.',
 schedule='Run three cases concurrently. Score R0 on 20 new starts per case before R1. Require at least 16 walking and at least 30% target events among the walking trials. Otherwise retain all failures and skip that R1. Each passing R0 independently triggers one R1 fit. No substitutions or tuning after scoring.',
 design='2M environment steps per fit. CPU PPO, 128 environments, 313 iterations, 10 epochs, 256 minibatch, learning rate 0.0003, no KL stopping. Within each pair initialize from scratch at the same training seed and check the initial parameter hash. Preserve physics, observation, control, termination, normalizer method, trial seeds, walking tests and samples. Use the 2M checkpoint and matching frozen normalizer.',
 starts={'cadence':[47401,460000,460019],'impact':[27401,461000,461019],'flight':[37401,462000,462019]},
 origins=origin,
 cadence='Reuse 4E.5 A as R0. R1 replaces the saturating per-step gain with the existing coverage term based on forward lead and elapsed time. Require >5 verified steps/s and median lead <0.30 m to label the fault. The paired change must reduce cadence by >=0.5 Hz, increase placement by >=5 cm, and cause no new hard landings.',
 impact='New R0 rewards forward swing clearance above 3.5 cm with saturation at 11.5 cm in single support on top of the coverage reward. No bonus for large force. R1 adds a bounded early-stance load penalty. Score a hard landing when the lower empirical 90th percentile of alternating foot strikes exceeds 4 body weights, using peak 20 ms moving averages in the first 80 ms of stance.',
 flight='Reclassify a frozen 4E.3 coverage policy, formerly a cadence repair, as an exploratory flight R0. Apply the 4D flight-specific 20% ceiling to both arms. A fault requires >10% time without support. Also report strict walking <=10% for every arm. R1 adds a 0.50 penalty when neither foot individually bears 5% body weight on the first substep. Independent scoring uses the original 500 Hz traces.',
 gates='Preserve eleven checks, full 8 seconds, score last 7. Each arm needs >=16/20 walks and R1 also needs >=16 strict. Match same starts when both walk within 0.20 m/s speed difference. Need >=10 matches, R0 target rate >=30%, R1 <=10%. No matches means unassessable. Do not count a non-walk as an absent fault.',
 limits='Two R0 checkpoints were selected retrospectively. Several cases share a reward family and the cadence R1 formulation also underlies flight R0. Independent starts test the frozen fits, not generalization across training seeds. Preserve prior work. Review motion separately before accepting any repair.')
s=json.dumps(doc,indent=2)+'\n'
Path('src/study.json').write_text(s)
Path('../../../outputs/Train5080/Phase4E6/Protocol.json').write_text(s)
