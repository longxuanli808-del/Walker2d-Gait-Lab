# The build includes the read-only feed's imports, telemetry and state reader above.
from datetime import datetime,timezone
smi=shutil.which('nvidia-smi')
def textval(value,unit='',decimals=0):
    return f'{value:.{decimals}f}{unit}' if isinstance(value,(int,float)) else '—'
def iterations(n):
    whole,part=divmod(n,2_000_000)
    return 313*whole+part//6400
def training_line(idx,job,total):
    n=job.get('steps',0)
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
    return (f'R{idx}  {status:10s}  {n:>10,} / {total:,} steps  {n/total:>6.1%}  '
            f"{job.get('iterations',iterations(n)):,} / {iterations(total):,} iterations  "
            f'{speed:,.0f} steps/s'+remaining)
def snapshot(m,history):
    q=m['queue']
    h=m['hardware']
    results=m['results'].get('results',[])
    skips=q.get('skipped') or {}
    print(f"\n{time.strftime('%H:%M:%S')} Windows  |  {q['status'].upper()}  |  "
          f"Scored {len(results)}  |  Skipped {len(skips)}  |  Planned {len(m['pairs'])}")
    print(f"CPU {h['cpu']:.0f}%  |  RAM free {h['availableGiB']:.2f} GiB  |  "
          f"GPU {textval(h.get('gpu'),'%')}  {textval(h.get('temp'),' °C')}  "
          f"VRAM {textval(h.get('vram'),' MiB')}  {textval(h.get('watts'),' W')}")
    if m['pairs']:
        scheduled=[p for p in m['pairs'] if str(p['index']) not in skips]
        total=2*sum(p['total'] for p in scheduled)
        trained=sum(job.get('steps',0) for p in scheduled for job in p['jobs'])
        flag=' maximum' if q['status']!='done' else ''
        print(f"All pairs  |  {trained:,} / {total:,} steps{flag}")
    row=next((p for p in m['pairs'] if p['index']==q.get('index')),None)
    if row and str(row['index']) not in skips:
        print(f"Pair {row['index']}  |  {row['case']}  |  {row['stage']}  |  Seed {row['seed']}")
        for i,job in enumerate(row['jobs']):
            print(training_line(i,job,row['total']))
            if job.get('error'): print(job['error'])
        if row['steps'] and '--compact' not in sys.argv:
            n=row['steps'][-1]
            for idx,k in enumerate(row['keys']):
                val=next((r for r in read(root/k/'previews.json',[]) if r['steps']==n),None)
                if val is None: continue
                s='short episode' if not val.get('preview_full') else ('walk passed' if val.get('gait') else 'walk missed')
                symptom=val.get('symptom') if val.get('gait') else None
                target='unscored' if symptom is None else 'present' if symptom else 'absent'
                print(f"R{idx} preview {n:,} | {s} | fault {target} | {textval(val.get('speed'),' m/s',2)} | "
                      f"{textval(val.get('step_hz'),' steps/s',2)} | {textval(100*val['placement_m'] if val.get('placement_m') is not None else None,' cm',1)}")
    for r in results:
        key=('scored',r['seed'])
        if key in history: continue
        history.add(key)
        n=r['matched']
        events=f"{r['R0_hits']}/{n} → {r['R1_hits']}/{n}" if n else 'no matched starts'
        outcome='PASS' if r['passed'] else 'MISS'
        missed=[k for k,v in r.get('gates',{}).items() if not v]
        if missed: outcome+='  |  Failed checks  '+', '.join(missed)
        print(f"{r['stage']} {r['seed']}  |  R0 walks {r['R0']['walking']}/20  |  "
              f"R1 walks {r['R1']['walking']}/20  |  Events {events}  |  {outcome}")
    for idx,reason in skips.items():
        key=('skipped',idx)
        if key not in history:
            print(f'Pair {idx} skipped  |  {reason}')
            history.add(key)
    if q.get('error'):print('Training error  | ', q['error'])
    if q.get('history'):
        msg=str(q['history'][-1])
        if msg not in history:
            history.add(msg)
            print('Last update  |  '+msg)
    sys.stdout.flush()

if __name__=='__main__':
    print('Phase 4E.4  /  Walker2d-v5  /  Rapid short steps  /  CPU PPO    Ctrl+C stops this view only.')
    print('Pilot and replication each run for 2M steps per arm. Both must pass to unlock validation.')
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
