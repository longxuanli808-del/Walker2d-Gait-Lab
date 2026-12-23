from pathlib import Path
import json,math,shutil
base=Path(__file__).resolve().parent
dest=base.parents[3]/'outputs/Train5080/B2'
assert dest.is_dir()
ref=base.parent/'records/results/b2walk01'
table=[]
for step in (1004800,1504000,2000000):
 c=json.loads((ref/f"clip-{step}.json").read_text())
 fs=c['frames'][:76]
 assert c['seed']==73000 and c['fps']==25 and all(f['episode']==1 for f in fs)
 assert fs[-1]['sample']==3*125
 speed=(fs[-1]['distance']-fs[0]['distance'])/3
 tilt=[math.degrees(math.atan2(f['shoulder'][0]-f['hip'][0],f['shoulder'][1]-f['hip'][1])) for f in fs[:75]]
 n=sum(v>20 for v in tilt)
 table.append(f'<tr><td>{step:,}</td><td>{speed:.2f} m/s</td><td>{n} / 75</td></tr>')
print(table)
content="""<section class="panel pad" style="margin-top:17px">
<h2>同一起点下，练得更久有改善吗？</h2>
<p style="margin:6px 0 9px">比较同一轮训练中三个阶段的前 3 秒，起始条件相同（种子 73000）。表中速度取 3 秒内的位移除以时间，倾角统计取最初 75 帧。</p>
<table style="width:100%;border-collapse:collapse;font-size:13px;text-align:left;line-height:2.2"><thead style="background:#f3f7fc"><tr><th>累计环境步</th><th>平均速度</th><th>前倾超过 20° 的帧数</th></tr></thead>
<tbody>"""+''.join(table)+"""</tbody></table>
<p style="margin-top:9px">在这组片段里，速度逐渐提高，大幅前倾的帧数也在增加。一组起始条件只能提供线索，无法预测继续训练后的表现。</p>
</section>"""
page=(base/'gait.html').read_text().replace('<footer>',content+'\n<footer>')
assert '练得更久' in page
(dest/'B2-步态诊断.html').write_text(page,encoding='utf-8')
for name,out in [('B2-Six.glb','B2-六方块.glb'),('viewer.html','B2-六方块预览.html'),('front.png','B2-六方块实模.png')]:
 shutil.copyfile(base/name,dest/out)

