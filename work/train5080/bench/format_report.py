from pathlib import Path
import sys,json,html
from datetime import datetime
from statistics import mean
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from make_bench_report import render,number,estimate
records=json.loads((base/sys.argv[1]/'benchmarks.json').read_text())
notes=(base/'conditions.txt').read_text()
doc=render(records,notes)
def best(env,device):
    return max((x for x in records if x['env']==env and x['device']==device),key=lambda x:x['fps'],default=None)
def numtime(x):return number(x)+' 秒'
def split(title):
    rs=[r for r in records if r['env']==title]
    content=''
    for r in rs:
        peak=number(r['torch_alloc_mib']) if r['torch_alloc_mib'] else '—'
        content+=f"""<tr><th>{r['device'].upper()} × {r['n_envs']}</th>
        <td>{number(r['other_total_seconds'])}</td><td>{number(r['update_total_seconds'])}</td>
        <td>{number(r['seconds'])}</td><td>{number(100*r['update_total_seconds']/r['seconds'])}%</td>
        <td>{peak}</td></tr>"""
    return f"""<h3>{title}</h3><div class="scroll"><table>
    <thead><tr><th>策略设备 × 环境数</th><th>采样、仿真等（秒）</th><th>PPO 更新（秒）</th>
    <th>计时合计（秒）</th><th>更新占比</th><th>PyTorch 分配峰值（MiB）</th></tr></thead>
    <tbody>{content}</tbody></table></div>"""
def winner_description(env):
    cpu=best(env,'cpu')
    gpu=best(env,'cuda')
    if not cpu or not gpu:return ''
    return f"""<p><b>{env}</b> 的最快 CPU 组为 {cpu['n_envs']} 环境，最快 CUDA 组为 {gpu['n_envs']} 环境，前者的吞吐量为后者的 <b>{cpu['fps']/gpu['fps']:.2f} 倍</b>。</p>"""
first=best('Walker2d-v5','cpu')
fast=sorted(records,key=lambda r:(0 if r['env'].startswith('Walker') else 1,-r['fps']))
choices=''.join(f'<option value="{r["fps"]}">{r["env"]} · {r["device"].upper()} × {r["n_envs"]} · {r["fps"]:,.0f} 步/秒</option>' for r in fast)
budget=f"""<section class="panel calc"><h2>把速度换成实验时长</h2>
<p>原方案的二维参考情景为筛选 12 次、试点重训 24 次，每次 200 万步，共 7,200 万步。按此次最快的二维 CPU 组外推，筛选约 <b>{estimate(24000000,first['fps'])}</b>，试点约 <b>{estimate(48000000,first['fps'])}</b>。</p>
<div class="choices">
<label>参考配置<select id="setting">{choices}</select></label>
<label>训练次数<input type="number" id="runs" min="1" max="10000" step="1" value="36"></label>
<label>每次步数（万）<input type="number" id="budget" min="1" step="1" max="100000" value="200"></label>
</div>
<output id="hours" aria-live="polite">{72000000/fast[0]['fps']/3600:.2f} 小时纯训练</output>
<p class="hint">仅作机器时间预算。基准采用批量大小 256，原方案建议从 64 起试。改用 64、加入接触检测或改变奖励后需要重测。长期训练的行为和耗时也会变化。未计启动、评估、录像、保存、重试、奖励生成及手工分析。</p>
</section>
<script>
const cfg=document.getElementById('setting'),runs=document.getElementById('runs'),budget=document.getElementById('budget'),out=document.getElementById('hours');
function update(){{
 const total=Number(runs.value)*Number(budget.value)*10000;
 if(!(total>0&&runs.validity.valid&&budget.validity.valid)){{out.textContent='请填写范围内的正整数';return;}}
 const seconds=total/Number(cfg.value);
 const duration=seconds>=3600 ? (seconds/3600).toFixed(2)+' 小时' : seconds>=60 ? (seconds/60).toFixed(2)+' 分钟' : seconds.toFixed(2)+' 秒';
 out.textContent='预计纯训练 '+duration+'   ·   '+total.toLocaleString('en-US')+' 步';
}}
for(const input of [cfg,runs,budget])input.addEventListener('input',update);
update();
</script>"""
breakdown=f"""<section class="panel timing"><h2>CPU 和 GPU 的时间差在哪里</h2>
{winner_description('Walker2d-v5')}{winner_description('Humanoid-v5')}
<p>两种配置都由 CPU 执行 MuJoCo 物理仿真。CUDA 组在显卡上运行小型策略网络，动作和观测频繁往返 CPU 与 GPU。每轮仅做少量网络计算，调度和同步成本可能抵消并行计算的优势。下面的数据分出了更新耗时，未单独测量数据传输时间。</p>
{split('Walker2d-v5')}{split('Humanoid-v5')}
<p class="hint">第一列耗时含环境步进、推理、进程通信和记录等工作。PPO 更新耗时按每轮训练前后同步后计时，共 32 轮。PyTorch 分配峰值仅含其 CUDA 张量等分配，不含整个驱动、桌面和其他程序。没有在 CPU 组记录 CUDA 张量分配。</p>
</section>"""
style="""
.choices{display:grid;gap:18px;grid-template-columns:2fr 1fr 1fr;margin:18px 0}.choices label{font-weight:600;color:#38536a}
.choices select,.choices input{display:block;width:100%;padding:10px;border:1px solid #bdcedc;border-radius:7px;font:inherit;font-weight:400;color:#19374c;background:white;margin-top:5px}
.calc p,.timing p{margin-top:10px}.timing h3{margin-top:16px}output{display:block;color:#00675f;font-size:21px;font-weight:700}
@media(max-width:750px){.choices{grid-template-columns:1fr}}
@media print{.calc{break-before:auto;margin-top:14px}.calc p,.timing p{font-size:12px}output{font-size:16px}.choices{margin:7px 0}.choices label,.choices input,.choices select{font-size:11px!important;padding:3px!important} .intro,.notes,.card{padding:12px 18px}.notes,.hint{font-size:12px}}
"""
doc=doc.replace('</style>',style+'</style>').replace('<section id="env1"',budget+'<section id="env1"',1).replace('<footer>',breakdown+'<footer>')
doc=doc.replace('本次最高中位速度','本次最快配置').replace('按每种配置的实测速度中位数排序。条形长度以此环境的最高中位速度为 100%。','按实测速度排序。条形长度以该环境本次最快配置为 100%。').replace('中位速度 · 步/秒','实测步/秒').replace('除以中位速度','除以实测速度').replace('MUJOCO &nbsp; / &nbsp; PPO','MUJOCO &nbsp; / &nbsp; PPO &nbsp; · &nbsp; 2026-12-14 &nbsp; · &nbsp; 芝加哥时间')
doc=doc.replace('2 个仿真环境','2 种仿真任务').replace('训练性能实测</h1>','训练性能实测 · 台式机</h1>')
doc=doc.replace('轮数</th>','测量次数</th>').replace('逐轮测量记录','整机资源采样').replace('轮次</th>','批号</th>')
Path(sys.argv[2]).write_text(doc,encoding='utf8')
