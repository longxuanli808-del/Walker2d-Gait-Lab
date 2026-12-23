from pathlib import Path
old=Path('../p4d')
for source in ['fetchd.py','rebuild.py','test_measures.py','receive.py','verify_export.py']:
 s=(old/source).read_text().replace('p4d01','p4e01').replace('Phase 4D','Phase 4E').replace('Phase4D','Phase4E').replace('deployd','deploye').replace('fetchd','fetche')
 if source=='rebuild.py':
    s=s.replace('every 4D','every 4E').replace('target,phase5','target').replace(', history','').replace("    sys.path.insert(0,str(Path(__file__).resolve().parent/'phase5'))",'')
    s=s.replace(' validation pairs skipped.', ' planned slots skipped.').replace('Walker2d · Paired gait screening','Walker2d · Rapid short steps')
    s=s.replace("assert n==(2000000 if stage=='pilot' else 10000000)","assert n==p.budget(stage)")
    s=s.replace("else:result='Pass'", """elif not score['gates']['lower_rate']:result='Cadence improvement below 0.5 steps/s'
        elif not score['gates']['longer_placement']:result='Placement gain under 5 cm'
        elif not score['gates']['no_new_impacts']:result='New hard landing'
        else:result='Pass'
        if stage=='extension':result='Diagnostic only. '+result
        assert score['passed']==all(score['gates'].values())""").replace("passed=score['passed'],missed=flags","passed=score['passed'],missed=flags,**score['changes']")
    s=s.replace('The flight recheck alone allows up to 20% for the paired comparison.','Both models use the same 11 checks.').replace('The cadence and impact studies exclude excess flight by design.','No trial above the flight ceiling qualifies for cadence scoring.')
    s=s.replace('A failed pilot stops that candidate.', 'A failed pilot stops confirmation. Any diagnostic retest stays separate.')
    s=s.replace("    info=history.build(folder/'results.json',phase5)",'''    info=dict(run=name,study=doc['verdict'],source_lock_sha256=digest(folder/'locked.json'),
        results_sha256=digest(folder/'results.json'),eligible_for_motion_review=doc['verdict']['cadence']=='MOTION REVIEW REQUIRED',
        skipped=p.skips(scores),promotion=False,other_cases=False)
    commit(target/'Screen.json',json.dumps(info,indent=2)+'\\n')''')
 if source=='receive.py':
    s=s.replace(",*sorted((here/'phase5').glob('*.py'))","").replace(",str(dest.parent/'Phase5')","").replace("report phase5_output","report")
 if source=='verify_export.py':
    s=s.replace("['phase5/test_phase5.py'],","").replace(",'phase5_output'","").replace(' and Phase 5 eligibility','')
    s='\n'.join(l for l in s.splitlines() if 'Eligibility.json' not in l)+'\n'
 Path(source.replace('fetchd','fetche')).write_text(s)

