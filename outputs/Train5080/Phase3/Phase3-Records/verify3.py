"""Local, standard-library replay checks. Never unpickle model files."""
from pathlib import Path
import sys,json,csv,math,zipfile,hashlib,struct,ast,statistics,itertools
from datetime import datetime
if (Path(__file__).parent/'results').exists():
    root=Path(__file__).resolve().parent
    dest=root/'tables';dest.mkdir(exist_ok=True)
    run='p3gait01'; res=root/'results'/run; diag=res/'diagnostics'
    names=['p3a101','p3b101','p3a302','p3b302']
else:
    from fetch import root,res,diag,run,dest,names
src=root/'training'/run
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(name,rows):
    with (dest/name).open('w',newline='',encoding='utf-8') as f:
        keys=list(dict.fromkeys(k for item in rows for k in item))
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def floats(z,name):
    b=z.read(name+'.npy');assert b[:8]==b'\x93NUMPY\x01\x00'
    off=10+int.from_bytes(b[8:10],'little')
    info=ast.literal_eval(b[10:off].decode('ascii').strip())
    assert info['descr']=='<f4' and not info['fortran_order']
    assert math.prod(info['shape'])*4==len(b)-off
    return memoryview(b)[off:].cast('f')
def segments(flags,min_n):
    a=[];i=0
    for value,g in itertools.groupby(flags):
        n=len(list(g));a.extend([value and n>=min_n]*n);i+=n
    return a
def verify_episode(z,r):
    a=str(r['start'])
    p=floats(z,'p'+a); f=floats(z,'f'+a);v=floats(z,'v'+a);u=floats(z,'a'+a);t=floats(z,'r'+a)
    n=r['steps']
    assert len(f)==n*20 and len(p)==len(v)==9*(n+1) and len(t)==n and len(u)==n*6
    assert abs(sum(t)-r['stock_return'])<.001
    assert abs(p[-9]-p[0]-r['distance'])<.00001
    if not r['full']:
        assert not r['gait'] and r['unilateral']==None
        return
    assert n==1000
    speed=(p[-9]-p[1125])/7
    tilt=math.degrees(sum(abs(x) for x in p[1136::9])/875)
    assert abs(speed-r['post_speed'])<1e-8 and abs(tilt-r['tilt_deg'])<1e-7
    right=list(f[2500::5]);left=list(f[2501::5])
    lesser=min(sum(right),sum(left))/(sum(right)+sum(left))
    assert abs(lesser-r['minor'])<1e-9
    weak=right if sum(right)<sum(left) else left
    count=0;longest=0
    for j in range(0,2501,250):
        s=sum(right[j:j+1000])+sum(left[j:j+1000])
        count=count+1 if s>=500 and sum(weak[j:j+1000])<=.10*s else 0
        longest=max(longest,count)
    assert r['consecutive_windows']==longest
    if r['eligible']:assert (lesser<=.15 and longest>=3)==r['unilateral']
    flags=[]
    for gate,field in ((.03,'flight_3'),(.05,'unloaded'),(.10,'flight_10')):
        gr,gl=[segments([x>=gate for x in ft],4) for ft in (right,left)]
        assert sum(not x and not y for x,y in zip(gr,gl))/3500==r[field]
        if gate==.05:flags=[gr,gl]
    last=0;switch=0
    for foot,group in itertools.groupby(int(x)-int(y) for x,y in zip(*flags)):
        if not foot or len(list(group))<10:continue
        if last and last!=foot:switch+=1
        last=foot
    assert switch==r['switches']
    slip=[]
    for j,ground in enumerate(flags):
        length=0;mask=[]
        for loaded,sliding in zip(ground,f[2502+j::5]):
            length=length+1 if loaded else 0
            mask.append(length>10 and sliding>.2)
        slip.append(segments(mask,40))
    frac=sum(x or y for x,y in zip(*slip))/3500
    assert frac==r['slip_fraction']
    assert (r['eligible'] and 1<=speed<=1.6 and tilt<=10 and r['unloaded']<=.10 and lesser>=.30 and switch>=7 and frac<=.10)==r['gait']
def checks():
    assert read(res/'queue.json')['status']=='done'
    stamp=read(diag/'audit-done.json')
    assert stamp['events']==sha(diag/'events.json') and stamp['lock']==sha(diag/'fixed.json')
    assert all(sha(src/f)==s for f,s in read(diag/'fixed.json')['files'].items())
    seed_hashes={};mem=[];profiles=[]
    for k in names:
        s=read(res/k/'summary.json');cfg=read(res/k/'config.json');z=read(res/k/'state.json')
        assert s['steps']==10**7 and z['status']=='done' and s['reloaded'] and cfg['seed']==int(k[3:])
        assert s['group']==k[2].upper() and len(z['clips'])==58 and cfg['envs']==128
        assert cfg['lock']==sha(root/'requirements-lock.txt')
        assert all(sha(src/f)==h for f,h in cfg['files'].items())
        assert seed_hashes.setdefault(cfg['seed'],s['initial'])==s['initial']
        c=read(res/k/'checkpoints.json')
        assert [a['steps'] for a in c]==cfg['save'] and len(c)==13
        for pt in c:
            f=root/'checkpoints'/run/k/('step-'+str(pt['steps']))
            assert sha(f.with_suffix('.zip'))==pt['model'] and sha(f.with_suffix('.pkl'))==pt['norm']
            with zipfile.ZipFile(f.with_suffix('.zip')) as zipf: assert zipf.testzip() is None
        rows=[json.loads(line) for line in (res/k/'metrics.jsonl').read_bytes().splitlines()]
        assert len(rows)==1566 and rows[0]['steps']==0 and rows[-1]['steps']==10**7
        assert all(v['steps']-x['steps'] in (3200,6400) for x,v in zip(rows,rows[1:]))
        mem.extend(rows)
        profiles.append(dict(train_seed=cfg['seed'],policy=s['group'],steps=s['steps'],hours=s['elapsed']/3600,seconds=s['elapsed'],start_utc=cfg['start'],end_utc=s['completed'],min_available_GiB=min(x['availableGiB'] for x in rows),peak_rss_GiB=max(x['rssGiB'] for x in rows)))
    assert len(set(seed_hashes.values()))==2
    for seed in seed_hashes:
        assert sha(res/f'p3a{seed}/clip-0.json')==sha(res/f'p3b{seed}/clip-0.json')
    print('Verified 52 model and normalization pairs, 4 retrainings, two distinct seed hashes.')
    print('Memory samples',len(mem),min(x['availableGiB'] for x in mem),'GiB min')
    write('Compute.csv',profiles)
    events=read(diag/'events.json')
    assert len(events)==12
    rows=[];init={};summaries=[]
    for case in events:
        key=case['label']
        assert case==read(diag/(key+'.audit.json'))
        m=read(diag/(key+'.json')); trace=diag/(key+'.npz')
        assert sha(trace)==m['sha256']
        train=case['train_seed']
        if train!=42:
            assert m['checkpoint'] in read(res/('p3'+case['group'].lower()+str(train))/'checkpoints.json')
        assert m['starts']==list(range(91000,91010) if train==42 else range(96000,96020))
        assert [x['start'] for x in case['rows']]==m['starts']
        header=dict(split='calibration' if train==42 else 'validation',train_seed=train,policy=case['group'],training_steps=case['steps'])
        with zipfile.ZipFile(trace) as z:
            assert len(z.namelist())==5*len(m['starts'])
            for x in case['rows']:
                assert init.setdefault(x['start'],x['initial_hash'])==x['initial_hash']
                verify_episode(z,x)
                rows.append(dict(**header,**x))
        e=case['rows'];eligible=[x for x in e if x['eligible']]
        a=dict(**header,n=len(e),full=sum(x['full'] for x in e),eligible=len(eligible),gait_pass=sum(x['gait'] for x in e),unilateral=sum(x['unilateral'] for x in eligible),relaxed_unilateral=sum(x['loose'] for x in eligible),strict_unilateral=sum(x['strict'] for x in eligible),pass_3pct=sum(x['gait_3'] for x in e),pass_10pct=sum(x['gait_10'] for x in e))
        for k in ('post_speed','tilt_deg','unloaded','minor','switch_hz','slip_fraction','slip_weighted_m_s'):
            a['eligible_mean_'+k]=statistics.mean(x[k] for x in eligible) if eligible else None
        summaries.append(a)
    write('Gait-Episodes.csv',rows);write('Gait-Summary.csv',summaries)
    print('Independent checks passed for',len(rows),'episodes and',len(init),'different start states.')
    return events
if __name__=='__main__':checks()

