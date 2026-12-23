from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
s=root/'src'
old=root.parent/'p4e11'
data=old/'archive/results/p4e11/heel1-47401'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def write(f,txt):
 if f.suffix=='.py':compile(txt,str(f),'exec')
 f.write_text(txt)
def replace(file,*pairs):
 txt=(old/file).read_text()
 for key,v in pairs:
    assert key in txt,key
    txt=txt.replace(key,v)
 write(root/file,txt)
replace('src/protocol.py',('18000000','26000000'))
replace('src/acquire.py',('if n==10000000:', 'if n==18000000:'))
replace('src/train.py',
 ('resumed==10000000 and total==18000000','resumed==18000000 and total==26000000'),
 ('p4e10/heel1-47401','p4e11/heel1-47401'),('steps=10000000,iterations=1565,adam_steps=390650','steps=18000000,iterations=2817,adam_steps=703170'),
 ('_n_updates==28170','_n_updates==40690'),('=={703170}','=={1015690}'),
 ('12520+28170','12520+40690'),('312520+703170','312520+1015690'),
 ('root_z=float(a[:,5].mean())','root_z=float(a[:,5].mean()),startup_adjustment=float(a[:,6].mean()),posture_credit=float(a[:,7].mean())'))
replace('src/batch.py',("arms=['H','V3']","arms=['H','V4']"),('p4e11','p4e12'),('v3_sha','v4_sha'),('18000000','26000000'),('10000000','18000000'),
 ('[12000000,14000000,16000000,26000000]','[20000000,22000000,24000000,26000000]'),
 ('530000,530020','540000,540020'),('703170','1015690'),('completed +18M','completed +26M'),
 ("assert screen['eligible_baseline'],'Source did not meet the walking and toe-support screen'",'''assert screen['walking']==13 and screen['symptom_n']==13, 'Source re-evaluation failed'
    note('Exploratory continuation. Prior V3 source below 16 walks. No qualification claimed.')'''))
replace('deploye.py',('p4e11','p4e12'),('Phase4E11','Phase4E12'),("('p4e07','p4e10')","('p4e07','p4e10','p4e11')"),("subprocess.run([str(v),'-I','-B','-X','utf8','-u',str(d/'viewer/live.py'),'--once'],check=True)","print((d/'queue.json').read_text()[-600:])"))
replace('preflight.py',('p4e10','p4e11'),('heel1-10000000S','heel1-18000000S'),("b'if n==10000000:',b'if n==0:'","b'if n==18000000:',b'if n==10000000:'"),
 ("'heel1') as old_h","'heel0') as old_h"),('v3','v4'),('H/V3','H/V4'),('a[4]-z[1]+b0[4]','a[4]-z[1]+b0[4]+b0[6]'),('10000000 and net._n_updates==28170 and steps=={703170}','18000000 and net._n_updates==40690 and steps=={1015690}'),('loaded H','loaded V3'))
orig=(old/'src/gait_reward.py').read_text()
new=orig[:orig.index('def staged')].replace('V3 replaces only the loaded-foot term','V4 adjusts startup and loaded posture').replace('LIMITS=((.11,1.275),(.08,1.245),(.05,1.215),(.02,1.185))','LIMITS=((.02,1.185),)*4')
new+="""
def posture(h,z,age,prev,progress,pitch,flex):
    # Magnitude of the vertical heel-to-toe offset in units of foot length.
    # A modest knee bend is rewarded near level, never extra credit for a crouch.
    near=math.exp(-max(0.,h-.017)/.030)
    low=prev is not None and max(h,prev)<=.02
    hold=0. if prev is None else math.exp(-max(0.,max(h,prev)-.017)/.016)
    flat=math.exp(-max(0.,abs(pitch)-.065)/.14)
    soft=math.exp(-((flex-.16)/.24)**2)
    trunk=math.exp(-max(0.,z-1.185)/.045)
    joint=flat*(.90+.55*soft)
    base=.65*unit((.17-h)/.15)+1.10*near+.75*trunk+1.15*hold+.90*int(low)
    weight=progress*unit((44-age)/16)
    return (base+joint)*weight,joint*weight

def startup(t,sep,vertical,angle,omega,z,term):
    # Symmetric between legs. Encourage separating the feet before the first transfer.
    weight=unit((250-t)/75.)
    split=unit((t-12)/38.)*unit((150-t)/40.)
    down=unit((1.10-z)/.20)
    descent=unit((-vertical-.36)/1.0)
    tilt=unit((abs(angle)-.12)/.25)
    turn=unit((abs(omega)-1.0)/2.)
    return weight*(1.15*split*unit(abs(sep)/.23)-1.4*down-1.05*descent-.70*tilt-.25*turn-8.*int(term))

"""
new+=orig[orig.index('class Walk'):orig.index('def selftest')].replace('v3','v4').replace('self.root_id=',"""self.knees=[self.g.model.joint(k).id for k in ('leg_joint','leg_left_joint')]
        self.root_id=""").replace('delta=0.','delta=joint=0.').replace('delta+=staged(h,z,self.age[j],prev,progress,limits)',"""pitch=10.*(float(d.xanchor[self.ankle[j],2])-float(d.geom_xpos[self.ids[1+j],2]))
                # Relative angle of thigh and shank, derived at the final contact substep.
                a=d.xanchor[self.hip]-d.xanchor[self.knees[j]]
                b=d.xanchor[self.knees[j]]-d.xanchor[self.ankle[j]]
                flex=math.acos(max(-1.,min(1.,float(a[0]*b[0]+a[2]*b[2])/.225)))
                v,k=posture(h,z,self.age[j],prev,progress,pitch,flex)
                delta+=v*unit((self.t-40)/110.)
                joint+=k*unit((self.t-40)/110.)""").replace("info['foot_trace']=(self.ticks,count,hits,clears,bonus,z)", """stability=0.
        if self.v4 and self.t<250:
            sep=float(d.xanchor[self.ankle[0],0]-d.xanchor[self.ankle[1],0])
            stability=startup(self.t,sep,float(d.qvel[1]),float(d.qpos[2]),float(d.qvel[2]),float(d.qpos[1]),term)
        info['foot_trace']=(self.ticks,count,hits,clears,bonus,z,stability,joint/max(1,count))""").replace('r+bonus,','r+bonus+stability,')
new+="""
def selftest():
    assert abs(credit(.02,2,True,1)-6)<1e-9 and credit(.02,28,True,1)==0
    def test(h=.015,p=.04,k=.16):
        return posture(h,1.18,10,h,1.,p,k)[0]
    assert abs(test()-6.)<1e-9 and test()>test(.03)>test(.1)
    assert test()>test(p=.30) and test()>test(k=0)>test(k=1)
    assert posture(.01,1.18,44,.01,1.,0,.16)==(0.,0.)
    assert startup(80,.25,0.,0.,0.,1.18,False)==startup(80,-.25,0.,0.,0.,1.18,False)>startup(80,0,0.,0.,0.,1.18,False)
    assert startup(115,0.,-1.,0.,0.,1.04,False)<0
    assert startup(250,.3,-2.,.5,3.,.78,True)==0
"""
write(s/'gait_reward.py',new)
d=json.loads((old/'src/study.json').read_bytes())
d.update(study='p4e12',source='p4e11/heel1-47401',checkpoint=json.loads((data/'checkpoints.json').read_bytes())[-1],config_sha=sha(data/'config.json'),prev_heel_sha=sha(old/'src/gait_reward.py'),v4_sha=sha(s/'gait_reward.py'),steps=26000000,levels=[20000000,22000000,24000000,26000000],
 design='Phase 4 exploratory continuation. Start both arms at the identical prior V3 +18M snapshot, optimizer and normalization. New episodes and matched random streams. Same PPO settings and 47401 training seed as 4E.11. Add 8M transitions in each arm. Step counts relative to C at 8M. The H arm here applies H reward to V3 weights and is distinct from the previous H policy.',
 intervention='H (heel0) uses original H. V4 (heel1) combines a startup term in the first 2 s and a loaded stance term derived from V3 with a flat foot and moderate knee bend. No changes to actions, observation, dynamics, initial states or gait detector. Differences are joint effects vs H, with no unchanged V3 training arm.',
 assessment='Source development performance 13/20 walking, below 16. Keep all gates unchanged and explicitly use this for exploratory recovery only. Development starts 481000–481019 at +18M, 20M, 22M, 24M, 26M. Preview 483000. Fixed endpoint 26M plus shared 18M reference at fresh starts 540000–540019. All failures in walking denominator. No best checkpoint selection.',
 criteria=d['criteria'].replace('Report U and H','Report H and V4'),
 formula='See gait_reward.py. V4 ramps loaded credit from tick 40 to 150 to deprioritize two-foot startup. Drop and tilt costs taper away at tick 250, with a bounded unsigned ankle separation bonus on ticks 13–149. Loaded reward in [0,6] combines near/held heel clearance, 2 cm event, torso ceiling, foot pitch and knee flexion near 0.16 rad. Progress and contact duration taper as in final V3. Stage_count and two_cm_count use 2 cm throughout. Training reads the last substep for load and stance geometry, then the post-step pose and velocity for startup costs.')
d.pop('v3_sha')
write(s/'study.json',json.dumps(d,indent=2,ensure_ascii=False)+'\n')
print(d['checkpoint'])
