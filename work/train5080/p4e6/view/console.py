# The build includes the read-only feed's imports, telemetry and state reader above.
from datetime import datetime,timezone
labels=('R0 baseline','R1 proposed')
names={'cadence':'Rapid short steps','impact':'Landing impact','flight':'Excess flight'}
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
    return (f'{labels[idx]}  {status:10s}  {n:>10,} / {total:,} steps  {n/total:>6.1%}  '
            f"{job.get('iterations',iterations(n)):,} / {iterations(total):,} iterations  "
            f'{speed:,.0f} steps/s'+remaining)
def snapshot(m,history):
    q=m['queue']
    h=m['hardware']
    results=m['results'].get('results',[])
    print(f"\n{time.strftime('%H:%M:%S')} Windows  |  {q['status'].upper()}  |  Completed cases {q.get('completed',0)} / {q.get('maximum',3)}")
    print(f"CPU {h['cpu']:.0f}%  |  RAM available {h['availableGiB']:.2f} GiB  |  "
          f"GPU {textval(h.get('gpu'),'%')}  {textval(h.get('temp'),' °C')}  "
          f"VRAM {textval(h.get('vram'),' MiB')}  {textval(h.get('watts'),' W')}")
    for row in m['pairs']:
        case=row['case']
        r=next((x for x in results if x['case']==case and x['seed']==row['seed']),{})
        print(f"{row['index']}  {names[case]}  |  Seed {row['seed']}  |  {row['phase']}"+('  |  R0 reused' if row['reused'] else ''))
        for i,job in enumerate(row['jobs']):
            if not job:
                if i==1: print('   R1 skipped' if row['phase']=='screen missed' else '   R1 waiting for baseline screen')
                continue
            print('   '+training_line(i,job,row['total']))
            if job.get('error'): print('   '+str(job['error']))
            if job.get('adam_steps') is not None and '--compact' not in sys.argv:
                print(f"      {job['adam_steps']:,} optimizer steps  |  Approx. KL {textval(job.get('kl'),'',5)}")
            arm=r.get('R'+str(i))
            if arm:
                n=arm['walking']
                events=f"{arm['symptom_n']}/{n}" if n else 'unscored'
                strict=f"  |  Strict walks {arm.get('strict_walks','—')}/20" if case=='flight' else ''
                print(f"      Evaluation  |  Full {arm['full']}/20  |  Walks {n}/20  |  Faults {events}"+strict)
            elif row['available'][i] and '--compact' not in sys.argv:
                n=row['available'][i][-1]
                val=next((r for r in read(root/row['keys'][i]/'previews.json',[]) if r['steps']==n),None)
                if not val:continue
                walking=val.get('preview_full') and val.get('gait')
                s='short episode' if not val.get('preview_full') else ('walk passed' if walking else 'walk missed')
                symptom=val.get('symptom') if walking else None
                tag='unscored' if symptom is None else 'present' if symptom else 'absent'
                target={'cadence':textval(val.get('step_hz'),' steps/s',2)+'  |  '+textval(100*val['placement_m'] if val.get('placement_m') is not None else None,' cm',1),
                        'impact':textval(val.get('landing_bw'),' BW',2),
                        'flight':textval(100*val['unloaded'] if val.get('unloaded') is not None else None,'%',2)+' unsupported'}[case]
                print(f"      Preview {n:,}  |  {s}  |  fault {tag}  |  {target}")
        if r.get('matched') is not None:
            n=r['matched']
            fault=f"{r['R0_hits']}/{n} to {r['R1_hits']}/{n}" if n else 'unscored'
            print(f"   Matched {n}/20  |  Paired faults {fault}  |  Pilot "+('met' if r.get('passed') else 'missed'))
    if q.get('error'):print('Training error  | ', q['error'])
    if q.get('history'):
        msg=str(q['history'][-1])
        if msg not in history:
            history.add(msg)
            print('Last update  |  '+msg)
    sys.stdout.flush()

if __name__=='__main__':
    print('Phase 4E.6  /  Walker2d-v5  /  Three walking cases  /  CPU PPO    Ctrl+C stops this view only.')
    print('Each policy has a 2M step budget. Only cases passing the R0 screen proceed to R1.')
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
