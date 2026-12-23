"""Create locked calibration and training sources from earlier study."""
from pathlib import Path
import json
old=Path('../p4d/src')
out=Path('src')
def convert(name,before,after):
    f=out/name;s=f.read_text()
    assert before in s
    f.write_text(s.replace(before,after))
def patch(s,a,b,replacement):
    i=s.index(a);j=s.index(b,i)
    return s[:i]+replacement+s[j:]
s=(old/'gait_reward.py').read_text().replace('Phase 4D Walker2d','Phase 4E Walker2d').replace("self.case in ('cadence','impact','flight')","self.case=='cadence'")
s=patch(s,'    def early_contact_cost','    def step','')
s=patch(s,'            if self.case==','            self.pulse=progress','''            if self.fixed:
                # Keep base credit to disfavor not stepping. Pay for *sustained*
                # alternating strides, avoiding extra credit for rapid short cycles.
                coverage=unit(dt/46.)*unit(lead/.36)
                smooth_coverage=math.exp(-((lead-.40)/.16)**2)
                credit*=.22+coverage*(1.30+.65*smooth_coverage)
''')
s=patch(s,"        if self.case=='flight':",'        reward=raw','        motion-=airborne\n')
(out/'gait_reward.py').write_text(s)
s=(old/'protocol.py').read_text()
s=patch(s,'cases=','def jobkey',"""cases=('cadence',)
plan=[('pilot','cadence',17401),('extension','cadence',18401),
      ('validation','cadence',19401),('validation','cadence',20401)]
def budget(stage):
    return {'pilot':2000000,'extension':4000000,'validation':10000000}[stage]
""").replace('Phase 4D','Phase 4E')
s=s.replace("x=310000+10000*((seed-7301)//1000)+100*cases.index(c)","x=410000+1000*plan.index((stage,c,seed))")
s=patch(s,'    return dict(case=c,stage=stage','def selftest()',"""    # A numerical pass must also improve cadence and placement. Do not
    # exchange rapid stepping for a new large impact on the matched starts.
    def delta(field):
        return mean(y[field]-x[field] for x,y in paired) if n else None
    gates.update(lower_rate=n>0 and delta('step_hz')<=-.5,
                 longer_placement=n>0 and delta('placement_m')>=.05,
                 no_new_impacts=n>0 and all(not y['hard_landing'] or x['hard_landing'] for x,y in paired))
    return dict(case=c,stage=stage,seed=seed,matched=n,starts=[t[0]['start'] for t in paired],
                R0_hits=hits[0],R1_hits=hits[1],R0=m0,R1=m1,gates=gates,passed=all(gates.values()),
                changes=dict(rate=delta('step_hz'),placement=delta('placement_m'),speed=delta('post_speed')))
def promising(r):
    # Diagnostic only. Screen for both fits approaching actual stepping.
    return all(min(r[a]['checks'][k] for k in ('pace','alternating','lead_ok','clearance_ok'))>=12
               for a in ('R0','R1'))
def skips(results):
    skip={}
    if not results:return skip
    p=results[0]
    if p['passed']:
        skip['2']='No diagnostic extension required'
        if len(results)>1 and not results[1]['passed']:
            skip['4']='First validation failed. Cannot qualify.'
    else:
        if not promising(p):skip['2']='No sustained alternating progress in both arms'
        skip['3']=skip['4']='Development pair did not pass. No confirmation.'
    return skip
def verdict(results):
    state='PENDING'
    if any(not a['passed'] for a in results):state='NOT QUALIFIED'
    elif [a['seed'] for a in results]==[17401,19401,20401]:state='MOTION REVIEW REQUIRED'
    return {'cadence':state}
""")
s=s.replace('9*20','4*20').replace('7301','17401').replace("post_speed=1.3, symptom=","post_speed=1.3,step_hz=3.5 if arm else 5.5,placement_m=.34 if arm else .19,hard_landing=False, symptom=").replace("and not skips([check(a,b)])","and set(skips([check(a,b)]))=={'2'}").replace("=={'4','7'}","=={'2','3','4'}")
s+="""
    a,b=fixture(0,20,6),fixture(1,20,2)
    b[1]['hard_landing']=True
    assert not check(a,b)['passed']
    assert verdict([])['cadence']=='PENDING'
    assert verdict([dict(seed=x,passed=True) for x in (17401,19401,20401)])['cadence']=='MOTION REVIEW REQUIRED'
"""
(out/'protocol.py').write_text(s)
for f in ('train.py','batch.py','sample.py','monitor.py'):
    s=(old/f).read_text().replace('Phase 4D','Phase 4E').replace('seed=191000','seed=401000')
    s=s.replace('from protocol import plan,jobkey','from protocol import budget,plan,jobkey').replace('from protocol import cases,plan','from protocol import budget,cases,plan')
    for st in ('mode','stage'):
        s=s.replace("2000000 if "+st+"=='pilot' else 10000000",'budget('+st+')')
    s=s.replace("        if stage=='pilot' and not score['passed']:\n            queue['history'].append(c+' long runs skipped after pilot review.')","        for i,reason in queue['skipped'].items():\n            line='Pair '+i+' skipped. '+reason\n            if line not in queue['history']:queue['history'].append(line)")
    (out/f).write_text(s)
spec=json.loads((old/'study.json').read_text())
for k in ('flight','impact'):spec.pop(k)
spec.update(study='p4e01',question='Can the cadence fault observed during exploration be reproduced and reduced by changing only the reward for successive alternate steps?',
 baseline='p4d01 impact0 seed 7302 at 2M supplied a discovery signal. Recheck the fixed model on starts 400000-400019, excluded from every decision. Reproduce that R0 reward exactly on new from-scratch fits. No archived weights used for these fits.',
 schedule='One 2M development pair. On failure, only if both arms reach 12/20 on each of speed, support changes, sustained leading exchanges and clearance, run one 4M independent diagnostic pair. That diagnostic cannot qualify or undo the miss. A passing pilot goes to two 10M validations in order. Stop confirmation on first failure. No other case or next phase in this queue.',
 seeds='Training 17401 pilot, 18401 optional diagnostic, 19401 and 20401 confirmation. Each uses 20 disjoint held-out reset IDs beginning at 410000, 411000, 412000, 413000 respectively. Display ID 401000 with resets, never scored.',
 walk=spec['walk'].split(', except')[0]+'. Unchanged checks from p4d01 cadence.',
 cadence='Over 5 verified alternating steps/s AND median forward placement under 0.30 m. R0 pays per accepted exchange. R1 scales that same credit with time and distance covered and favors consistent, longer strides. Same physics, code outside reward and thresholds. No action override.',
 decision=spec['decision']+' Require at least 0.5 fewer verified steps/s, 0.05 m longer placement averaged over matched starts, and no new matched hard landings. Diagnostic extensions never replace required endpoints.',
 interpretation='A passing pair is numerical evidence only. Independent blinded motion review required before expansion. Any subsequent design uses new IDs. Save all failures.')
(out/'study.json').write_text(json.dumps(spec,indent=2)+'\n')

