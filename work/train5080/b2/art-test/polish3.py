from pathlib import Path
p=Path('art-test/first.js').read_text()
p=p.replace("      return [x-.24*fall,ry*power(s,.94)-.195*fall,rz*power(c,.94)];","""      const jaw=.115+.54*Math.pow(limit((x-.175)/.236,0,1),1.95);
      return [x-.235*fall,ry*power(s,.94)-jaw*fall,rz*power(c,.94)];""")
p=p[:p.index("  // Hood-to")] + p[p.index("  // Squircle"):]
p=p.replace("  // Squircle", """  // Tucked seam under the chin, integral to the sweatshirt.
  rings(spine,orange,[[.476,0,0,0],[.50,.2,.218,.012],[.567,.242,.269,.016],
    [.618,.271,.287,.004],[.728,.324,.336,-.018],[.825,.357,.373,-.01],[.88,0,0,-.01]],.83);
  // Squircle""")
p=p.replace("    const browLine=[[-.043,.14],[-.018,.128],[.012,.104],[.017,.077]];","")
p=p.replace("    const curve=[[.062,.128],[.085,.164],[.092,.202],[.078,.242],[.058,.259]];", "    const curve=[[.024,.135],[.046,.164],[.053,.197],[.047,.225],[.029,.247]];")
p=p.replace("  // Swept fringe","  const bangs=group(cranium,0,.031,0);\n  // Swept fringe")
pos=p.index("  // Swept fringe")
p=p[:pos]+p[pos:].replace("soft(cranium,","soft(bangs,")
p=p.replace("arm.rotation.x=-.284*s","arm.rotation.x=-.412*s")
p=p.replace("0,.43,.282*s", "0,.43,.291*s")
p=p.replace("  const tongue","  const tongue")
Path('player/model3d.js').write_text(p)
