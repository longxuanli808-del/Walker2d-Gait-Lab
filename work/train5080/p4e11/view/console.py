# The build includes the read-only feed's imports, telemetry and state reader above.
from datetime import datetime,timezone
labels=('H   Current heel reward','V3  Staged heel reward')
smi=shutil.which('nvidia-smi')
def textval(value,unit='',decimals=0):
    return f'{value:.{decimals}f}{unit}' if isinstance(value,(int,float)) else '—'
def iterations(n):
    whole,part=divmod(n,2_000_000)
    return 313*whole+part//6400
def training_line(idx,job,total):
    n=job.get('steps',10_000_000)
    speed=job.get('fps') or 0
    status=job.get('status','waiting')
    remaining=''
    if status=='running':
        try:
            gap=(datetime.now(timezone.utc)-datetime.fromisoformat(job['updated'])).total_seconds()
        except (KeyError,ValueError,TypeError):
            gap=0
        if gap>90:
            status='stale'
            remaining=f'  No progress for {gap:.0f}s'
        elif speed:
            m,s=divmod(round(max(0,total-n)/speed),60)
            remaining=f'  ETA {m:02d}:{s:02d}'
    return (f'{labels[idx]}  {status:10s}  +{n:,} / +{total:,} steps  extension {max(0,n-10_000_000)/(total-10_000_000):>6.1%}  '
            f"{job.get('iterations',iterations(n)):,} / {iterations(total):,} iterations  "
            f'{speed:,.0f} steps/s'+remaining)
def posture(x):
    missed=x.get('no_lower')
    return (f"Heel {textval(x.get('heel_cm'),' cm',1)}  |  Pitch {textval(x.get('pitch_deg'),'°',1)}"
            f"  |  No lowering {textval(100*missed if missed is not None else None, '%',1)}"
            f"  |  {textval(x.get('step_hz'),' steps/s',2)}"
            f"  |  Lead {textval(100*x['placement_m'] if x.get('placement_m') is not None else None,' cm',1)}")
def report(title,arm):
    n=arm.get('walking')
    def count(key):
        return f"{arm[key]}/{n}" if n and arm.get(key) is not None else 'unscored'
    print(f"      {title}  |  Walks {textval(n)}/20  |  Toe support {count('symptom_n')}  |  Rapid short steps {count('fast_n')}")
    if '--compact' not in sys.argv:print('         '+posture(arm))
def snapshot(m,history):
    q=m['queue']
    h=m['hardware']
    results=m['results']
    rows=results.get('history') or results.get('results',[])
    print(f"\n{time.strftime('%H:%M:%S')} Windows  |  {q['status'].upper()}  |  Evaluated checkpoints {q.get('completed',0)} / {q.get('maximum',4)}")
    print(f"CPU {h['cpu']:.0f}%  |  RAM available {h['availableGiB']:.2f} / {h['totalGiB']:.2f} GiB  |  "
          f"GPU {textval(h.get('gpu'),'%')}  {textval(h.get('temp'),' °C')}  "
          f"VRAM {textval(h.get('vram'),' MiB')}  {textval(h.get('watts'),' W')}")
    common=(results.get('heldout') or {}).get('source')
    if common:report('Shared held-out start +10M',common)
    for row in m['pairs']:
        print(f"Persistent toe support  |  Steps after C at 8M  |  Seed {row['seed']}  |  {row['phase']}")
        for i,job in enumerate(row['jobs']):
            print('   '+training_line(i,job,row['total']))
            if job.get('error'): print('   '+str(job['error']))
            if job.get('adam_steps') is not None and '--compact' not in sys.argv:
                print(f"      {job['adam_steps']:,} optimizer steps  |  Approx. KL {textval(job.get('kl'),'',5)}")
            k='R'+str(i)
            latest=max((x for x in rows if x.get(k)),key=lambda x:x[k].get('steps',x.get('steps',0)),default=None)
            if latest:report(f"Evaluation at +{latest[k].get('steps',latest.get('steps',0)):,}",latest[k])
            final=(results.get('heldout') or {}).get(k)
            if final:report("Held-out starts +18M",final)
            if row['available'][i] and '--compact' not in sys.argv:
                n=row['available'][i][-1]
                val=next((r for r in read(root/row['keys'][i]/'previews.json',[]) if r['steps']==n),None)
                if not val:continue
                walking=val.get('preview_full') and val.get('gait')
                s='short episode' if not val.get('preview_full') else ('walk passed' if walking else 'walk missed')
                def flag(key):
                    return 'unscored' if not walking or val.get(key) is None else 'present' if val[key] else 'absent'
                print(f"      Preview +{n:,}  |  {s}  |  Toe support {flag('symptom')}  |  Rapid short steps {flag('fast_short')}")
                if val.get('preview_full'):print('         '+posture(val))
        verdict=results.get('verdict')
        if isinstance(verdict,dict):verdict=verdict.get('heel')
        if verdict:print('   Evaluation status  | ', verdict)
    if q.get('error'):print('Training error  | ', q['error'])
    if q.get('history'):
        msg=str(q['history'][-1])
        if msg not in history:
            history.add(msg)
            print('Last update  |  '+msg)
    sys.stdout.flush()

if __name__=='__main__':
    print('Phase 4E.11  /  Walker2d-v5  /  Staged heel reward  /  CPU PPO    Ctrl+C stops this view only.')
    print('Both start from H at +10M after C and train 8M more to +18M. Each evaluation uses 20 starts.')
    print('System-wide hardware use. ETA excludes evaluation. Each preview uses one start.')
    psutil.cpu_percent(None)
    time.sleep(.25)
    history=set()
    try:
        while True:
            start=time.monotonic()
            data=state()
            snapshot(data,history)
            if '--once' in sys.argv or data['queue']['status'] in ('done','failed'):break
            time.sleep(max(.1,2-time.monotonic()+start))
    except (KeyboardInterrupt,BrokenPipeError):
        pass
