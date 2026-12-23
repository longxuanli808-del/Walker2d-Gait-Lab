from pathlib import Path
old=Path('../p4b/src/gait_reward.py').read_text()
s=old[:old.index('        # A single contact')].replace('        self.balance=0.', '''        self.bias=0.
        self.prev_x=None
        self.last_good=0
        self.last_t=0
        self.last_len=0.
        self.pulse=0.
        self.gaps=[0,0]
        self.high=[0.,0.]
        self.balance=0.''').replace('        self.contact_buf=np.zeros(6)','''        self.contact_buf=np.zeros(6)
        self.hip_id=self.g.model.joint("thigh_joint").id
        self.ankles=[self.g.model.joint(s).id for s in ("foot_joint","foot_left_joint")]''')
s+='''        if self.fixed:
            value=self.repair(g,r,l,raw-speed+tracking,upright_cost,instability)
            return obs,float(value),term,trunc,info
'''
s+=old[old.index('        # A single contact'):old.index("            if self.fixed:reward-=self.fast_cost")].replace("                if self.case=='cadence' and self.fixed:\n                    self.fast_cost=.85*max(0.,min(1.,(31-since)/16.))\n",'')
s+= """        elif self.case=='impact':
            reward=base-upright_cost+exchange+.50*ground
        else:raise ValueError(self.case)
        return obs,float(reward),term,trunc,info

    def repair(self,g,r,l,base,posture,instability):
        # Motion shaping uses only simulation state, with no clock, action override or reference playback.
        d=g.data
        hip=d.xanchor[self.hip_id]
        a,b=d.geom_xpos[self.ids[1]],d.geom_xpos[self.ids[2]]
        xr,xl=float(a[0]),float(b[0])
        xr0,xl0=xr-hip[0],xl-hip[0]
        zr=a[2]-abs(a[2]-d.xanchor[self.ankles[0],2])-.06
        zl=b[2]-abs(b[2]-d.xanchor[self.ankles[1],2])-.06
        dx=xr-xl
        if self.prev_x is None:self.prev_x=(xr,xl)
        vr,vl=(xr-self.prev_x[0])*125,(xl-self.prev_x[1])*125
        self.prev_x=(xr,xl)
        pace=max(0.,min(1.,self.vel/TARGET))
        # A new credit requires a different *forward* landing after a real swing.
        # A trailing touch cannot reset the eligible side, even after a long delay.
        self.pulse*=.927
        for j,(on,z,lead,sign) in enumerate(((r,zr,dx,1),(l,zl,-dx,-1))):
            if not on:
                self.high[j]=max(self.high[j],z)
                self.gaps[j]+=1
                continue
            gap=self.gaps[j]
            lift=self.high[j]
            self.gaps[j]=0
            self.high[j]=0.
            dt=self.t-self.last_t
            if gap>=6 and sign!=self.last_good and lead>.10 and dt>=19 and lift>.012:
                size=math.exp(-((lead-.405)/.18)**2)
                rhythm=math.exp(-((dt-41)/18)**2)
                sym=math.exp(-((lead-self.last_len)/.125)**2)
                paired=self.last_good and dt<85
                self.pulse=pace*(.20+.55*size+(.65*sym+.45*rhythm if paired else 0.))
                self.last_good=sign
                self.last_t=self.t
                self.last_len=lead
        # Phase-free swing shaping. As the hip moves over the planted foot,
        # the OTHER foot should rise, pass it and come down in front.
        spring=0.
        if r!=l:
            stance,swing,h,v,sv=(xr0,xl0,zl,vl,vr) if r else (xl0,xr0,zr,vr,vl)
            phase=max(0.,min(1.,(.20-stance)/.41))
            arc=math.sin(math.pi*phase)**2
            goal=-.21*math.cos(math.pi*phase)
            align=math.exp(-((swing-goal)/.145)**2)
            clearance=math.exp(-((h-.073*arc)/.047)**2)
            follow=math.exp(-((v-(.4+3.45*arc))/2.25)**2)
            spring=pace*(.75*align+.40*clearance+.36*follow+.32*align*clearance)
            spring-=.16*min(2.,abs(sv))
        # Penalize a persistent front leg separately from contact-time imbalance.
        self.bias=.981*self.bias+.019*max(-1.,min(1.,dx/.27))
        self.balance=.988*self.balance+.012*(int(r)-int(l))
        drift=min(1.,(self.bias/.65)**2)
        center=min(2.,((xr0+xl0)/.36)**2)
        stale=min(1.,max(0.,(self.t-self.last_t-56)/44))
        # Smoothed force penalty uses the final contact solve per control tick.
        normal=0.
        for i,ct in enumerate(d.contact):
            if ct.efc_address<0:continue
            other=ct.geom2 if ct.geom1==self.ids[0] else ct.geom1 if ct.geom2==self.ids[0] else -1
            if other in self.ids[1:]:
                mj.mj_contactForce(g.model,d,i,self.contact_buf)
                normal+=max(0.,float(self.contact_buf[0]))
        now=normal/self.weight
        load=(now+self.load1+self.load2)/3.
        self.load2,self.load1=self.load1,now
        landing=min(5.,max(0.,load-1.6)**2)
        aircost=(.65+1.05*min(1.,self.air/9)) if self.air else 0.
        slow=.40*min(1.,max(0.,(self.double-10)/15))
        cost=.55*drift+.48*center+.36*stale+.30*abs(self.balance)
        strength=.76 if self.case=='impact' else .48
        if self.case=='cadence':
            cost+=.32*min(1.,max(0.,(abs(vr-vl)-4.5)/3.))
        return base-1.25*posture-1.65*instability+spring+self.pulse-cost-aircost-slow-strength*landing
"""
compile(s,'gait_reward.py','exec')
Path('src/gait_reward.py').write_text(s)

