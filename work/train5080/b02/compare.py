"""Offline PPO pair report. Usage: python3 compare.py b01.json b02.json report.html"""
import json
import math
from pathlib import Path
from statistics import median
import sys

TASKS = {"Walker2d-v5": "二维", "Humanoid-v5": "三维"}
DEVICES = ("cpu", "cuda")
COUNTS = (1, 4, 8, 16)
KEYS = [(task, dev, n) for task in TASKS for dev in DEVICES for n in COUNTS]
FIXED = dict(steps=65536, seed=42, warmup=2048, rollout=2048, batch_size=256, n_epochs=10,
             steps_per_rollout=2048, threads=1, weights_changed=True, finite=True)
METRICS = [
    ("ram_min_avail_gib", "最低可用内存", "GiB", 2),
    ("ram_peak_pct", "内存峰值", "%", 1),
    ("cpu_avg", "CPU 均值", "%", 1),
    ("gpu_util_max", "GPU 峰值", "%", 0),
    ("gpu_peak_mib", "显存峰值", "MiB", 0),
    ("gpu_temp_max", "GPU 最高温", "°C", 0),
    ("torch_alloc_mib", "张量分配峰值", "MiB", 2),
]


def read(path, run):
    records = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(records, list) or len(records) != 16:
        raise ValueError(f"{run} 需要 16 行测试结果。")
    result = {}
    for r in records:
        key = r["env"], r["device"], r["n_envs"]
        if key not in KEYS or key in result:
            raise ValueError(f"{run} 未知或重复的配置 {key}")
        for name, expected in dict(FIXED, run=run, workers={1:0,4:4,8:8,16:8}[key[2]]).items():
            if r.get(name) != expected:
                raise ValueError(f"{run} {key} 的 {name} 应为 {expected}，实际为 {r.get(name)}。")
        for name in ("seconds", "fps", *(m[0] for m in METRICS)):
            x = r.get(name)
            if x is None and name not in ("seconds", "fps"):
                continue
            if type(x) not in (int, float) or not math.isfinite(x) or x < 0:
                raise ValueError(f"{run} {key} 的 {name} 无效。")
        if r["seconds"] <= 0 or not math.isclose(r["seconds"] * r["fps"], r["steps"], rel_tol=1e-5):
            raise ValueError(f"{run} {key} 的计时、速度或步数不符。")
        result[key] = r
    return result


def fmt(x, digits=2):
    if x is None:
        return "—"
    s = f"{x:,.{digits}f}"
    return s.rstrip("0").rstrip(".") if digits else s


def delta(x, unit="%", lower=False):
    value = round(x, 2)
    trend = -value if lower else value
    token = "up" if trend > 0 else "down" if trend < 0 else "same"
    sign = "+" if value > 0 else "−" if value < 0 else ""
    return f'<span class="{token}">{sign}{fmt(abs(value))}{unit}</span>'


def change(a, b, metric="fps"):
    return 100 * (b[metric] / a[metric] - 1)


def duration(t):
    if t >= 3600:
        return fmt(t/3600) + " 小时"
    if t >= 60:
        return fmt(t/60) + " 分钟"
    return fmt(t) + " 秒"


def label(key):
    return f'{key[1].upper()} × {key[2]}'


def fastest(data, env, device=None):
    return max((k for k in KEYS if k[0] == env and (not device or k[1] == device)),
               key=lambda k: data[k]["fps"])


def extreme(data, field, fn):
    vals = [r[field] for r in data.values() if r.get(field) is not None]
    return fn(vals) if vals else None


def overview(a, b):
    cards = []
    for i, env in enumerate(TASKS, 1):
        ka, kb = fastest(a, env), fastest(b, env)
        speed = b[kb]["fps"]
        cards.append(f"""<a href="#e{i}" class="card">
        <div class="line"><h2>{TASKS[env]} · {env}</h2><small>查看配对明细 ↓</small></div>
        <p class="hero">{fmt(speed)} <small>步/秒</small></p>
        <div class="line"><b>b02 最快 · {label(kb)}</b>{delta(change(a[ka],b[kb]))}</div>
        <p class="muted">b01 最快 · {label(ka)}　{fmt(a[ka]['fps'])} 步/秒</p></a>""")
    d = [change(a[key],b[key]) for key in KEYS]
    a_low = extreme(a, "ram_min_avail_gib", min)
    b_low = extreme(b, "ram_min_avail_gib", min)
    plus = sum(x > 0 for x in d)
    minus = sum(x < 0 for x in d)
    old_s, new_s = (sum(r["seconds"] for r in data.values()) for data in (a,b))
    old_peak, new_peak = (extreme(data, "ram_peak_pct", max) for data in (a,b))
    direction = "减少" if new_s<old_s else "增加" if new_s>old_s else "变化"
    return f"""<section class="intro">
    <div class="tag">PPO　/　MUJOCO　 ·　台式机复测</div>
    <h1>系统内存从 16 GiB 到 32 GiB</h1>
    <p>同一台 Ryzen 7 9800X3D 与 RTX 5080 台式机，比较 16 组配置的训练速度和资源占用。</p>
    <div class="headline"><div>配对速度变化中位数<strong>{delta(median(d))}</strong></div>
    <div>跑得更快的配置<strong>{plus} / 16 组</strong></div>
    <div>整机最低可用内存<strong>{fmt(a_low)} → {fmt(b_low)} GiB</strong></div></div>
    </section>
    <div class="cards">{''.join(cards)}</div>
    <p class="outcome">两轮各计时 1,048,576 步。合计用时从 <b>{fmt(old_s)} 秒</b> 到 <b>{fmt(new_s)} 秒</b>，{direction} {fmt(abs(old_s-new_s))} 秒，不含初始化和预热。整机内存占用峰值从 <b>{fmt(old_peak)}%</b> 到 <b>{fmt(new_peak)}%</b>。</p>
    <p class="note">上方卡片比较各轮最快配置，配置可能不同。16 组逐一配对后，{plus} 组加快、{minus} 组减慢、{16-plus-minus} 组持平。
    每种配置每轮只测一次，无法分离内存、后台负载和其他波动的影响，也不能由吞吐量推断收敛或步态质量。</p>"""


def forecast(a,b):
    lines = []
    for env in TASKS:
        for dev in DEVICES:
            for run, data in (("b01", a), ("b02", b)):
                k = fastest(data, env, dev)
                rate = data[k]["fps"]
                cells = ''.join(f'<td>{duration(n/rate)}</td>' for n in (1_000_000,5_000_000,10_000_000))
                lines.append(f"""<tr class="{run}"><th scope="row">{TASKS[env]} · {dev.upper()}</th>
                <td>{run}</td><td>{k[2]}</td><td>{fmt(rate)}</td>{cells}</tr>""")
    return f"""<section class="panel">
    <h2>各设备最快配置的训练用时估算</h2>
    <p>按每个任务、每台设备的最高实测速度推算。不含启动、预热、评估、保存和录像时间。长时间运行的速度可能变化。</p>
    <div class="scroll" tabindex="0"><table><thead><tr><th>任务 · 策略设备</th><th>批次</th>
    <th>环境数</th><th>步/秒</th><th>100 万步</th><th>500 万步</th><th>1,000 万步</th></tr></thead>
    <tbody>{''.join(lines)}</tbody></table></div></section>"""


def task_page(idx, env, a, b):
    keys = [key for key in KEYS if key[0]==env]
    scale = max(data[k]["fps"] for data in (a,b) for k in keys)
    rows = []
    resources = []
    for k in keys:
        before, after = a[k], b[k]
        old, new = before["fps"], after["fps"]
        name = f'<th scope="row">{label(k)}</th>'
        attr = ' class="split"' if k[1:] == ("cuda",1) else ""
        graph = f"""<div class="bars" aria-hidden="true"><i style="width:{100*old/scale:.2f}%"></i>
        <i style="width:{100*new/scale:.2f}%"></i></div>"""
        rows.append(f"""<tr{attr}>{name}<td>{graph}</td><td>{fmt(old)}</td><td>{fmt(new)}</td>
        <td>{delta(change(before,after))}</td><td>{fmt(before['seconds'])}</td><td>{fmt(after['seconds'])}</td>
        <td>{delta(after['seconds']-before['seconds'],'',True)}</td>
        <td>{delta(change(before,after,'seconds'),'%',True)}</td></tr>""")
        vals = []
        for m, _, _, digits in METRICS:
            x, y = before.get(m), after.get(m)
            cell = '—' if x is None and y is None else f'<span>{fmt(x,digits)}</span> → <b>{fmt(y,digits)}</b>'
            vals.append(f'<td>{cell}</td>')
        resources.append(f'<tr{attr}>{name}{"".join(vals)}</tr>')
    headers = ''.join(f'<th>{title}<small>{unit}</small></th>' for _,title,unit,_ in METRICS)
    win = fastest(b,env)
    device_lines = []
    for dev in DEVICES:
        key=fastest(b,env,dev)
        device_lines.append(f'<b>{label(key)}</b> 达到 {fmt(b[key]["fps"])} 步/秒')
    return f"""<section class="panel task" id="e{idx}">
    <div class="line"><h2>{TASKS[env]} · {env}</h2><span class="badge">复测最快　{label(win)}</span></div>
    <p>复测中，{"，".join(device_lines)}。速度越高越好，耗时越低越好。</p>
    <div class="legend"><span>b01　16 GiB</span><span>b02　32 GiB</span>
    <small>每组 65,536 步，条形长度按本任务两轮最高速度缩放。</small></div>
    <div class="scroll" tabindex="0"><table class="pair"><thead>
    <tr><th>设备 × 环境数</th><th>速度对比</th><th>b01 步/秒</th><th>b02 步/秒</th>
    <th>速度变化</th><th>b01 秒</th><th>b02 秒</th><th>相差秒数</th><th>耗时变化</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div>
    <h3>整机资源与显卡张量分配　<small>b01 → b02</small></h3>
    <div class="scroll" tabindex="0"><table class="res"><thead><tr><th>设备 × 环境数</th>{headers}</tr></thead>
    <tbody>{''.join(resources)}</tbody></table></div>
    <p class="muted">除张量分配外均为整机值，约每秒采样一次。峰值可能漏掉短时波动。可用内存取最低值。张量分配取 PyTorch 记录的 CUDA 分配峰值。横线表示未记录或不适用。</p>
    </section>"""


def budget(a,b):
    env="Walker2d-v5"
    ka,kb=fastest(a,env),fastest(b,env)
    old,new=a[ka]["fps"],b[kb]["fps"]
    rows=[]
    for name,num in (("筛选",12),("试点重训",24),("合计",36)):
        count=num*2_000_000
        rows.append(f"""<tr><th scope="row">{name}</th><td>{num}</td><td>{fmt(count//10000)} 万步</td>
        <td>{duration(count/old)}</td><td>{duration(count/new)}</td><td>{delta(change(a[ka],b[kb],"seconds"),"%",True)}</td></tr>""")
    return f"""<section class="panel budget">
    <h2>按原方案估算二维实验用时</h2>
    <p>12 次筛选加 24 次试点重训，每次 200 万步。按每轮最快的二维配置逐次运行，b01 对应 {label(ka)}，b02 对应 {label(kb)}。</p>
    <p class="total">32 GiB 条件下，7,200 万步的纯训练时间约为 <b>{duration(72_000_000/new)}</b>。</p>
    <div class="scroll" tabindex="0"><table><thead><tr><th>阶段</th><th>次数</th><th>累计步数</th>
    <th>b01 预计</th><th>b02 预计</th><th>用时变化</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
    <p class="note"><b>预算的适用范围</b>　两轮均以小批量 256 计时，原方案建议从 64 起试。改成 64、加入接触检测或改变奖励后应重新测速。预估未包含进程启动、预热、评估、录像、模型保存、失败重试与人工分析。</p>
    </section>"""


METHOD = """<section class="panel method"><h2>测试方法与读数</h2>
<dl>
<dt>系统与显卡</dt><dd>b01 固件识别系统内存 16 GiB，Windows 可管理 15.13 GiB。b02 识别两条各 16 GiB，Windows 可管理 31.13 GiB。两轮显卡均报告 16,303 MiB 显存。</dd>
<dt>训练过程</dt><dd>两轮从头初始化各组策略，随机种子 42。每组预热 2,048 步后再计时 65,536 步，包括采样、仿真和 32 轮 PPO 更新。每轮 2,048 步，小批量 256，训练 10 遍。策略和价值网络各两层，每层 64 个单元，学习率 0.0003。关闭渲染。</dd>
<dt>策略与仿真</dt><dd>CPU 和 CUDA 指策略计算设备，两组的 MuJoCo 物理仿真都在 CPU 上运行。PyTorch 算子和算子间线程各为 1。单环境使用主进程，4、8、16 个环境分别使用 4、8、8 个仿真子进程。</dd>
<dt>配对方法</dt><dd>按仿真任务、策略设备和环境数匹配。变化率为（b02 ÷ b01 − 1）× 100%，相差秒数为 b02 减 b01。速度和耗时互为倒数，变化百分比不必相等。绿色表示更快或更省时，棕色表示相反方向。所有运算均先计算后四舍五入。</dd>
<dt>检查范围</dt><dd>两轮合计 32 次计时，每条记录均通过策略权重变化和参数有限性检查。短跑速度用于安排计算资源，无法衡量长期策略表现。</dd>
</dl></section>"""


CSS="""
*{box-sizing:border-box}
:root{--ink:#142f45;--muted:#52687b;--line:#dce6ed;--old:#8298b1;--new:#00766b}
html{background:#f0f5f8;color:var(--ink);font:15px/1.65 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
body,h1,h2,h3,p,dl,dd{margin:0}main{max-width:1220px;margin:auto;padding:36px 24px}
.intro,.panel,.card{background:white;border-radius:16px;padding:24px 28px;border:1px solid var(--line)}
.intro{color:white;background:linear-gradient(110deg,#142d46,#204968);border:0;padding:30px}
.tag{font-size:13px;font-weight:650;letter-spacing:2px;color:#8be8d9}
h1{font-size:clamp(24px,4vw,36px);margin:5px 0}h2{font-size:21px}h3{font-size:17px;margin:18px 0 6px}
p{margin-top:6px}.panel>p{color:var(--muted);font-size:14px}.intro p{color:#d7e6f5}
.headline{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;border-top:1px solid #ffffff3d;padding-top:16px;margin-top:20px;color:#d6e5f5;font-size:14px}
.headline strong{display:block;font-size:clamp(18px,2.5vw,25px);color:white}
.headline .up{color:#8be8d9}.headline .down{color:#ffd9ab}.headline .same{color:white}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:16px 0}
.outcome{margin:4px 0 10px;font-size:14px}
.card{display:block;color:inherit;text-decoration:none}.card:hover,.card:focus-visible{border-color:var(--new)}
.line,.legend{display:flex;align-items:center;justify-content:space-between;gap:6px 12px;flex-wrap:wrap}
.card small,.badge{color:var(--new);font-size:13px;font-weight:600}.badge{background:#e5f7f3;border-radius:20px;padding:5px 14px}
.hero{font-size:32px;font-weight:750;line-height:1.4;margin:12px 0}.hero small{font-size:15px}
.note{border-left:3px solid #6787aa;padding:5px 14px;color:#405d75;font-size:14px}
.muted,small{color:var(--muted);font-size:13px}.panel{margin:20px 0 0;scroll-margin:14px}
.up,.down,.same{font-weight:650}.up{color:#007465}.down{color:#a54917}.same{color:#546a7b}
.scroll{overflow-x:auto;margin-top:12px}table{width:100%;border-collapse:separate;border-spacing:0;white-space:nowrap;font-size:14px}
th,td{padding:9px 10px;text-align:right;border-bottom:1px solid #e4ebf1}
th{text-align:right;font-weight:600;background:#fff}th:first-child{text-align:left;position:sticky;left:0}
thead th{color:var(--muted);font-size:13px;background:#f3f7fa}
.b02>*,.budget tbody tr:last-child>*{background:#edf8f5}.split>*{border-top:2px solid #a3b8ca}
tbody tr:hover>*{background:#eef4fb}.legend{justify-content:flex-start;margin-top:14px;font-size:13px}
.legend span:before{content:"";display:inline-block;border-radius:3px;width:17px;height:8px;margin-right:6px;background:var(--old)}
.legend span+span:before{background:var(--new)}.legend small{margin-left:auto}
.pair th:nth-child(2){width:24%;text-align:left}.bars{min-width:124px;background:#f1f5f9;border-radius:3px}
.bars i{display:block;height:7px;background:var(--old);border-radius:2px}.bars i+i{background:var(--new);margin-top:3px}
.res{font-size:13px}.res th,.res td{padding:7px 6px}.res small{display:block;font-size:11px}
.res td span{color:var(--muted)}.res b{font-weight:600}
.panel .total{font-size:17px;color:var(--ink);margin:14px 0}.total b{font-size:22px;color:var(--new)}
.panel .note{margin-top:18px}.budget tbody tr:last-child{font-weight:650}
dl{display:grid;grid-template-columns:120px auto;gap:14px 24px;margin-top:14px;font-size:14px}
dt{font-weight:700}dd{color:var(--muted)}
@media(max-width:740px){main{padding:14px 10px}.panel,.card,.intro{padding:16px}.cards{grid-template-columns:1fr}.headline{grid-template-columns:1fr 1fr}.headline div:last-child{grid-column:span 2}.legend small{margin-left:0}h2{font-size:18px}dl{grid-template-columns:1fr;gap:3px}dt{margin-top:7px}}
@media print{@page{size:A4 landscape;margin:9mm}
html{background:#fff;font-size:12px;print-color-adjust:exact;-webkit-print-color-adjust:exact}
main{max-width:none;padding:0}.intro,.card{padding:10px 16px}.headline{padding-top:6px;margin-top:6px}
h1{font-size:23px}h2{font-size:17px}h3{font-size:14px;margin:12px 0 3px}.hero{font-size:22px;margin:4px 0}
.headline strong{font-size:18px}.card h2{font-size:15px}.cards{margin:8px 0}
.panel,.panel p,.note,.legend,small,.muted,dl{font-size:11px}.panel{border:0;padding:0;margin-top:9px}
.task,.budget{break-before:page;margin-top:0}.scroll{overflow:visible;margin-top:6px}
table,.res,thead th{font-size:11px}td,th,.res td,.res th{padding:4px 5px}
th:first-child{position:static}.card .line small{display:none}.res small{font-size:10px}
dl{gap:6px 14px}.method{margin-top:18px}.legend{margin-top:8px}tr{break-inside:avoid}
}
"""


def report(a,b):
    details="".join(task_page(i, env, a, b) for i,env in enumerate(TASKS,1))
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>PPO 台式机复测 · 16 GiB 与 32 GiB</title><style>{CSS}</style></head>
    <body><main>{overview(a,b)}{forecast(a,b)}{details}{budget(a,b)}{METHOD}</main></body></html>"""


if __name__=="__main__":
    if len(sys.argv)!=4:
        sys.exit(__doc__)
    old,new=read(sys.argv[1],"b01"),read(sys.argv[2],"b02")
    dst=Path(sys.argv[3])
    if dst.resolve() in {Path(x).resolve() for x in sys.argv[1:3]}:
        raise ValueError("输出文件不能覆盖实测 JSON。")
    dst.write_text(report(old,new),encoding="utf-8")
