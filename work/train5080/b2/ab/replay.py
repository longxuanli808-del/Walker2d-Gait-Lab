from collect_ab import dest,data,store,home,run,state
import json,re,subprocess
def make():
    s=state()
    assert s['status']=='done' and len(s['clips'])==58 and s['clips'][-1]==10**7
    scores={}
    for group in 'AB':
        for path in (store/'results'/run/group).glob('eval-*.json'):
            v=json.loads(path.read_bytes())['metrics']
            scores.setdefault(v['steps'],{})[group]=v
    assert len(scores)==12 and all(len(x)==2 for x in scores.values())
    assert scores[10**7]['A']==s['A']['metrics'] and scores[10**7]['B']==s['B']['metrics']
    clips={n:json.loads((data/f'clip-{n}.json').read_bytes()) for n in s['clips']}
    arc=dict(state=s,clips=clips,scores=scores)
    j=json.dumps(arc,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    tpl=(home/'index.html').read_text()
    art=(home/'art.js').read_text()
    assert '</script' not in art
    tpl=tpl.replace('Follow latest','Last step').replace('Latest evaluation','Evaluation').replace("archive?'Offline replay'","archive?'Offline replay'")
    tpl=tpl.replace('Metrics show the latest evaluation, regardless of clip selection.','Metrics use the most recent evaluation at or before the selected step. Select a starred step for an exact match.')
    tpl=tpl.replace("k===0?'Untrained · 0 steps':fmt(k)+' steps'","(k===0?'Untrained · 0 steps':fmt(k)+' steps')+(archive.scores[k]?'  ★':'')")
    tpl=tpl.replace("set('source','Replay · '", """const scoreStep=Math.max(...Object.keys(archive.scores).map(Number).filter(n=>n<=k));
  for(const g of groups){
   const v=archive.scores[scoreStep][g];
   set('ms'+g,fmt(scoreStep)+' steps · '+v.n+' episodes');
   [dec(v.speed,2),dec(v.flight*100)+'%',dec(v.tilt)+'°',v.completion+' / '+v.n].forEach((value,i)=>set('m'+g+i,value))
  }
  set('source','Replay · '""")
    tpl=tpl.replace("$('follow').onclick=()=>{following=!following;if(following){playing=true;if(state)sync(state)}updateButtons()};","$('follow').onclick=()=>{following=true;playing=true;pick(archive.state.total,true);updateButtons()};")
    assert 'const scoreStep' in tpl and '★' in tpl
    html=tpl.replace('<script src="art.js"></script>','<script>window.AB_ARCHIVE='+j+';</script>\n<script>'+art+'</script>')
    assert not re.search(r'[\u3400-\u9fff]',html) and '<script src' not in html
    out=dest/'AB-Replay.html'
    temp=home/'check_archive.js'
    temp.write_text('\n'.join(re.findall(r'<script>(.*?)</script>',html,re.S)))
    subprocess.run([str(home.parent/'export/runtime/bin/node'),'--check',str(temp)],check=True)
    out.write_text(html)
    print(out.name,out.stat().st_size,len(clips),'pairs',len(scores),'scored checkpoints')
if __name__=='__main__':make()
