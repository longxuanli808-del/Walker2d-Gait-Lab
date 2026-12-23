from pathlib import Path
s=Path("art.orig.js").read_text()
s=s.replace(" shadow(hip[0]+.06,.83,.10);"," function groundShadow(){\n shadow(hip[0]+.06,.83,.10);").replace(" // The front panel"," }\n // The front panel")
start=s.index(" function raw(){")
end=s.index(" function aligned(",start)
s=s[:start]+""" function raw(){
  for(const i of [1,0]){
   const [k,a,heel,toe]=legs[i],col=i?'#4ea9ff':'#ff812e';
   bone([hip,k,a],.112,'#09213a');bone([heel,toe],.153,'#09213a');
   bone([hip,k,a],.073,col);bone([heel,toe],.113,col);
   for(const v of [k,a]){bone([v,v],.091,'#0d2746');bone([v,v],.05,'#fff')}
  }
  bone([hip,sh],.115,'#0b2237');bone([hip,sh],.076,'#e9f0f7');
  for(const v of [hip,sh]){bone([v,v],.117,'#0d2746');bone([v,v],.067,'#fff')}
 }
"""+s[end:]
s=s.replace(" if(mode==='raw')raw();",""" function actor(asBones,at){
 c.save();c.translate((at-.44)*w/s,0);groundShadow();
 if(asBones)raw();""")
s=s.replace("]],.035,'#098b82');","]],.044,'#16cd94');")
s=s.replace(" c.restore()\n};\n})();",""" c.restore()
 }
 if(mode==='both'){
   actor(false,.30);actor(true,.71)
 }else actor(mode==='raw',.485);
 c.restore()
};
})();""")
assert "actor(true,.71)" in s
Path("art.js").write_text(s)

