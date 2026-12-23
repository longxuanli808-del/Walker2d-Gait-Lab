from pathlib import Path
import re,subprocess
s=Path('index.zh.html').read_text()
s=s.replace('zh-CN','en').replace('"PingFang SC","Microsoft YaHei"','Arial')
s=s.replace('<button data-v="b2" aria-pressed="true">B2 小人','<button data-v="both" aria-pressed="true">Both</button><button data-v="b2" aria-pressed="false">Avatar').replace("mode='b2'","mode='both'")
s=s.replace('<footer class="row">','''<div class="legend"><span><i></i>Left leg</span><span><i></i>Right leg</span><span><i></i>Ground contact</span><span>Each avatar and skeleton show the same motion.</span></div>
<footer class="row">''')
s=s.replace('footer{font-size:12px;', '''.legend{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px 20px;font-size:12px;color:#425978;margin-top:14px}
.legend span{display:flex;align-items:center;gap:6px}.legend i{background:#4ea9ff;height:4px;width:17px;border-radius:3px}.legend span:nth-child(2) i{background:#ff812e}.legend span:nth-child(3) i{background:#16bd84}
footer{font-size:12px;''')
s=s.replace('@media(max-width:1060px)', '''.live b,.measure b{white-space:nowrap} footer.row{gap:24px}footer span:last-child{text-align:right}
@media(max-width:1130px)''').replace('max-width:900px','max-width:990px').replace('max-width:660px','max-width:740px')
s=s.replace('</style>', '''@media(max-width:740px){.live b{font-size:12px}.measure small,.live small{font-size:10px;white-space:normal;line-height:1.2;min-height:24px;display:grid;place-items:center}.measure b{font-size:13px}.controls #rates{margin-left:0}#stepPicker{max-width:145px}.legend{font-size:11px;gap:5px 12px}footer span{display:block}footer span:last-child{text-align:left}.head b{font-size:11px}.title .group{gap:4px}.desc{line-height:1.25}.title{min-height:84px}}
</style>''')
for a,b in [
('双足步态对照','Gait comparison'),('Walker2d-v5　/　PPO　·　每组 1,000 万步','Walker2d-v5  /  PPO  ·  10M steps per policy'),
('同步播放同一步数的独立评估片段，每段 8 秒。两组各自重置回合，B2 头部与摆臂仅供展示，膝踝跟随真实关节。','Both clips span 8 s at the same training step. Episodes reset independently. Head and arm motion is illustrative.'),
('下方统计随最新评估更新，切换片段不改变统计。','Metrics show the latest evaluation, regardless of clip selection.'),
('等待配对片段','Waiting for both clips'),('正在读取','Loading'),('选择两组相同训练步数的片段','Select a shared training step'),('等待片段','Waiting for clips'),('跟随最新','Follow latest'),('暂停','Pause'),('同步进度，可用方向键逐帧查看','Seek both clips. Use arrow keys to step through frames.'),('骨架','Skeleton'),
('原始奖励','Original reward'),('步行奖励','Gait-shaped reward'),('Walker2d-v5 默认设置','Default Walker2d-v5 objective'),('目标 1.3 m/s · 交替支撑与直立约束','1.30 m/s target · Upright, alternating gait'),('等待训练','Waiting'),('等待连接','Connecting'),(' 组步态回放',' gait replay'),('回合重置','Episode reset'),('当前回合','Episode'),('瞬时速度 m/s','Speed (m/s)'),('躯干倾角','Torso tilt'),('脚部状态','Foot contact'),('最新评估','Latest evaluation'),('等待结果','Awaiting results'),('均速 m/s','Mean speed (m/s)'),('腾空占比','Time airborne'),('平均绝对倾角','Mean |tilt|'),('满 8 秒回合','Full 8 s episodes'),
('画面绘制失败，','Render error. '),('双脚触地','Both'),('右脚触地','Right'),('左脚触地','Left'),('双脚腾空','Airborne'),('直立','Upright'),('后仰 ','Back '),('前倾 ','Fwd '),('两组样本尚未配对','Awaiting matching clips'),('同步回放 · ','Replay · '),('无法加载 ','Unable to load step '),(' 步配对片段，','. '),
('训练中断，请检查进度日志。','Training stopped. Check the run log.'),('训练中断','Interrupted'),('训练中','Training'),('评估中','Evaluating'),('已完成','Complete'),('中断','Interrupted'),('离线回放','Offline replay'),('缓存回放','Cached replay'),('未训练 · 0 步','Untrained · 0 steps'),('无法载入数据，','Unable to load data. '),('，正在重试','. Retrying.'),('播放','Play'),(' 步/秒',' steps/s'),(' 步',' steps'),(' 回合',' episodes'),(' 秒',' s'),('　',' · ')
]:s=s.replace(a,b)
assert not re.search('[一-龥]',s),[t for t in s.splitlines() if re.search('[一-龥]',t)]
Path('english.test.js').write_text(s.split('<script>')[-1].split('</script>')[0])
subprocess.run(['../export/runtime/bin/node','--check','english.test.js'],check=True)
Path('index.html').write_text(s)
w=Path('watch.zh.py').read_text().replace("'段'","'paired clips'").replace('同步暂时中断，将自动重试。','Connection interrupted. Retrying.').replace('已打开本机双窗口','Opened the comparison at').replace('A / B 双窗口','A/B gait comparison').replace('按 Ctrl+C 关闭查看，不影响训练。','Press Ctrl+C to close the viewer. Training will continue.')
assert not re.search('[一-龥]',w)
compile(w,'watch.py','exec')
Path('watch.py').write_text(w)
dst=Path('../../../../outputs/Train5080/AB/player')
for f in ('art.js','watch.py','index.html'):
 q=dst/(f+'.tmp')
 q.write_bytes(Path(f).read_bytes())
 q.replace(dst/f)

