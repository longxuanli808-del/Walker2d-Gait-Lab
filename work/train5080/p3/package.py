from verify3 import *
from fetch import here
from shutil import copyfile
def report():
    table='';units='';sens=[];allcases=read(diag/'events.json')
    cases=sorted(allcases[4:],key=lambda x:(-x['steps'],x['train_seed'],x['group']))
    for c in cases:
        e=c['rows'];g=c['group'];n=c['train_seed'];ck=c['steps']//1000000
        a=[x for x in e if x['eligible']]
        avg=lambda k:statistics.mean(r[k] for r in a)
        table+=f"""<tr><td>{ck}M</td><td>{n}</td><th class="{g}">{g}</th><td>{len(a)}/20</td><td>{sum(x['gait'] for x in e)}/20</td><td>{avg('post_speed'):.2f}</td><td>{avg('tilt_deg'):.1f}°</td><td>{avg('unloaded'):.2%}</td><td>{avg('minor'):.2%}</td><td>{avg('switch_hz'):.2f}</td><td>{sum(x['unilateral'] for x in a)}/{len(a)}</td></tr>"""
        if g=='B' and ck==10:
            def variant(t):
                return sum(x['eligible'] and x['pace'] and x['upright'] and x['ground'] and x['alternating'] and x['low_slip'] and x['minor']>=t for x in e)
            sens.append((variant(.29),variant(.3),variant(.31)))
        for x in a:
            if g=='B' and ck==10:
                units+=f"""<circle cx="{100+640*(x['minor']-.25)/.25:.2f}" cy="{(38 if n==101 else 92)+((x['start']%5)-2)*5}" r="3.9" fill="{'#b43a31' if x['minor']<.30 else '#15538b' if n==101 else '#ce5309'}" opacity=".8"><title>Seed {n} · Start {x['start']} · {x['minor']:.3%}</title></circle>"""
    assert sens==[(20,20,20),(20,19,5)]
    axis=''.join(f'<text x="{100+i*128}" y="141" text-anchor="middle">{25+i*5}%</text>' for i in range(6))
    template=(here/'report.html').read_text()
    s=template.replace('%%ROWS%%',table).replace('%%POINTS%%',units).replace('%%AXIS%%',axis)
    assert '%%' not in s
    (dest/'Phase3-Report.html').write_text(s)
def pack():
    copyfile(here/'verify3.py',root/'verify3.py')
    copyfile(here/'description.md',root/'README.md')
    files=[p for p in sorted(root.rglob('*')) if p.is_file() and p.name!='SHA256SUMS']
    checklist=''.join(sha(p)+'  '+p.relative_to(root).as_posix()+'\n' for p in files)
    (root/'SHA256SUMS').write_text(checklist)
    with zipfile.ZipFile(dest/'Phase3-Records.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files+[root/'SHA256SUMS']:z.write(f,f.relative_to(root).as_posix())
    with zipfile.ZipFile(dest/'Phase3-Records.zip') as z:
        assert z.testzip() is None
        for f in files:assert sha(f)==hashlib.sha256(z.read(f.relative_to(root).as_posix())).hexdigest()
    print(len(files),'entries, verified round trip')
if __name__=='__main__':checks();report();pack()
