from pathlib import Path
import json,hashlib
prev=Path('../p4e13')
ref=prev/'archive/results/p4e13/queue.json'
assert hashlib.sha256(ref.read_bytes()).hexdigest()==json.loads(Path('src/study.json').read_bytes())['comparison_scores']
archived={k:{x:v[x] for x in ('walking','strict_walks','symptom_n','unloaded')} for k,v in json.loads(ref.read_bytes())['scores'].items() if k.startswith('s37401-flight1-')}
assert len(archived)==7
s=(prev/'live13.py').read_text().replace('p4e13','p4e14').replace('4E.13','4E.14').replace('flight1-37401','flight0-37401').replace('R1  {n:,}', 'R0  {n:,}').replace('RAM free','RAM available').replace('))}/3','))}/2')
s=s[:s.index('def scores(q):')]+'archived='+repr(archived)+'\n'+"""def scores(q):
    print('Test       Steps   R0 walks  Strict  Excess  Flight    |  R1 walks  Strict  Excess  Flight')
    def summary(t):
        n=t['walking']
        mean=f"{t['unloaded']:.2%}" if n else '--'
        count=f"{t['symptom_n']}/{n}" if n else 'n/a'
        return f"{n:>2}/20    {t['strict_walks']:>2}/20   {count:>5}  {mean:>7}"
    for held in (False,True):
        for m in ((2,10) if held else (2,4,6,8,10)):
            tag=f's37401-flight0-{m}M'+('-hold' if held else '')
            t=q.get('scores',{}).get(tag)
            if t:
                other=archived[tag.replace('flight0','flight1')]
                print(f"{'Holdout' if held else 'Dev':9}  {m:>2}M    {summary(t)}   |   {summary(other)}")
    print('R0 live, R1 archived. Excess and mean flight time use qualifying walks only. n/a = no qualifying walk.')
"""+s[s.index('def update():'):]
Path('live14.py').write_text(s)
Path('install_live14.py').write_text((prev/'install_live13.py').read_text().replace('live13.py','live14.py').replace('Phase4E13','Phase4E14'))
