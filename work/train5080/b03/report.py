"""Offline B03 report. Usage: python3 report.py verified/benchmarks.json report.html"""
from pathlib import Path
import json
import math
import sys

TASKS = {"Walker2d-v5": "二维行走", "Humanoid-v5": "三维人形"}
DEVICES = {"cpu": "CPU", "cuda": "GPU"}
COUNTS = (16, 32, 64, 128, 200)
KEYS = [(task, n, dev) for task in TASKS for n in COUNTS for dev in DEVICES]
FIXED = dict(run="b03", workers=8, rollout=6400, warmup=6400, steps=128000,
             batch_size=256, n_epochs=10, seed=42, threads=1,
             weights_changed=True, finite=True)


def load(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or len(rows) != len(KEYS):
        raise ValueError("需要包含 4 组对照的 20 组实测记录。")
    data = {}
    for row in rows:
        key = row["env"], row["n_envs"], row["device"]
        if key not in KEYS or key in data:
            raise ValueError(f"未知或重复配置 {key}")
        for field, expected in FIXED.items():
            if row.get(field) != expected:
                raise ValueError(f"{key} 的 {field} 应为 {expected}，收到 {row.get(field)}")
        for field in ("fps", "seconds", "cpu_avg", "ram_peak_pct", "ram_min_avail_gib",
                      "gpu_peak_mib", "gpu_temp_max", "gpu_util_max"):
            x = row[field]
            if type(x) not in (int, float) or not math.isfinite(x) or x < 0:
                raise ValueError(f"{key} 的 {field} 无效")
        if not math.isclose(row["seconds"] * row["fps"], row["steps"], rel_tol=1e-5):
            raise ValueError(f"{key} 的步数、秒数和吞吐量不符")
        data[key] = row
    return data


def change(data, key):
    task, _, dev = key
    return (data[key]["fps"] / data[task, 16, dev]["fps"] - 1) * 100


def diff(x):
    if abs(x) < 0.005:
        return "持平" if x == 0 else ("增加" if x > 0 else "减少") + "不足 0.01%"
    return ("+" if x > 0 else "−") + f"{abs(x):.2f}%"


def winner(data, task):
    return max((k for k in KEYS if k[0] == task), key=lambda k: data[k]["fps"])


def crossover(data, task):
    gpu, ties = [], []
    for n in COUNTS:
        delta = data[task, n, "cuda"]["fps"] - data[task, n, "cpu"]["fps"]
        if delta > 0:
            gpu.append(str(n))
        elif delta == 0:
            ties.append(str(n))
    if not gpu and not ties:
        return "五种并行规模下，CPU 都更快。"
    if len(gpu) == len(COUNTS):
        return "五种并行规模下，GPU 都更快。"
    parts = []
    if gpu:
        parts.append("并行 " + "、".join(gpu) + " 个环境时，GPU 更快")
    if ties:
        parts.append("并行 " + "、".join(ties) + " 个环境时，两者相同")
    if len(ties) + len(gpu) < len(COUNTS):
        parts.append("其余规模下 CPU 更快")
    return "。".join(parts) + "。"


def card(data, task, scale):
    best = winner(data, task)
    _, nbest, dbest = best
    speed = data[best]["fps"]
    comparison = ("同设备的对照组最快" if nbest == 16
                  else f"相对同设备 16 环境组 {diff(change(data, best))}")
    rows = []
    for n in COUNTS:
        bars = []
        for dev, label in DEVICES.items():
            key = task, n, dev
            rate = data[key]["fps"]
            flag = ' class="max"' if key == best else ""
            bars.append(f"""<div class="bar {dev}"><span>{label}</span>
              <div class="track" aria-hidden="true"><i style="width:{rate/scale*100:.3f}%"></i></div>
              <b{flag}>{rate:,.1f}</b></div>""")
        rows.append(f"""<div class="pair"><div class="count">{n}<small>{'对照' if n==16 else '环境'}</small></div>
                    <div>{''.join(bars)}</div></div>""")
    return f"""<article>
    <div class="line"><h2>{TASKS[task]}</h2><span class="sub">{task}</span></div>
    <div class="headline"><strong>{speed:,.1f}</strong> 步/秒 <b class="tag {dbest}">{DEVICES[dbest]} × {nbest} 最快</b></div>
    <p class="sub">{comparison}</p>
    <div class="chart">{''.join(rows)}</div>
    <p class="result">{crossover(data,task)}</p>
    </article>"""


def table(data, task):
    best = winner(data, task)
    rows = []
    for k in KEYS:
        if k[0] != task:
            continue
        _, n, dev = k
        r = data[k]
        d = change(data, k)
        clr = "positive" if d > 0 else "negative" if d < 0 else ""
        gain = "对照" if n == 16 else diff(d)
        rowcls = "best" if k == best else ""
        rows.append(f"""<tr class="{rowcls}">
        <th scope="row"><span class="num">{1+KEYS.index(k):02d}</span><span class="dot {dev}"></span>{DEVICES[dev]} × {n}</th>
        <td>{6400//n}</td><td><b>{r['fps']:,.1f}</b></td><td class="{clr}">{gain}</td>
        <td>{r['seconds']:.2f}</td><td>{r['cpu_avg']:.1f}%</td>
        <td>{r['ram_peak_pct']:.1f}%</td><td>{r['ram_min_avail_gib']:.2f}</td>
        <td>{r['gpu_util_max']:.0f}%</td><td>{r['gpu_peak_mib']:,.0f}</td>
        <td>{r['gpu_temp_max']:.0f}</td></tr>""")
    headers = [("组号 · 策略设备","× 环境数"),("每个环境","步/轮"),("总速度","步/秒"),
               ("速度变化","相对 16"),("计时","秒"),("CPU","平均占用"),("内存","占用峰值"),
               ("可用内存","最低 GiB"),("GPU","占用峰值"),("显存","峰值 MiB"),("GPU 温度","最高 °C")]
    heads = "".join(f'<th scope="col">{top}<small>{bottom}</small></th>' for top,bottom in headers)
    cpu, cuda = (data[task,200,d] for d in DEVICES)
    costs = "，".join(
        f"{device} 组更新网络用了 {rec['update_total_seconds']:.2f} 秒，采样与其他操作用了 {rec['other_total_seconds']:.2f} 秒"
        for device,rec in (("CPU",cpu),("GPU",cuda)))
    return f"""<section class="detail">
      <div class="line"><h2>{TASKS[task]} · 计时与资源</h2><span class="sub">浅绿色行标出本任务最快组</span></div>
      <div class="scroll" tabindex="0" role="region" aria-label="{task} 明细"><table>
      <thead><tr>{heads}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>
      <p class="timing"><b>200 个环境下的用时分布</b>　{costs}。</p>
      </section>"""


def report(data):
    scale = max(r["fps"] for r in data.values())
    seconds = sum(r["seconds"] for r in data.values())
    floor = min(r["ram_min_avail_gib"] for r in data.values())
    peak = max(r["gpu_temp_max"] for r in data.values())
    peak_usage = max(r["ram_peak_pct"] for r in data.values())
    comparisons = sum(data[t,n,"cuda"]["fps"] > data[t,n,"cpu"]["fps"] for t in TASKS for n in COUNTS)
    charts = "".join(card(data,t,scale) for t in TASKS)
    details = "".join(table(data,t) for t in TASKS)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>并行训练测速 · PPO · b03</title><style>{CSS}</style></head>
<body><main>
<header>
<div class="brand">PPO　/　MuJoCo　 ·　台式机实测　B03</div>
<h1>同时训练多少个小人最快？</h1>
<p>Ryzen 7 9800X3D　·　GeForce RTX 5080　·　32 GB 内存</p>
<div class="metrics">
<div>GPU 快于 CPU 的次数<strong>{comparisons} / 10</strong></div>
<div>整机最低可用内存<strong>{floor:.2f} GiB</strong></div>
<div>整机内存占用峰值<strong>{peak_usage:.1f}%</strong></div>
<div>GPU 最高温度<strong>{peak:.0f} °C</strong></div>
</div></header>
<p class="guide">每个环境运行一个小人，同组的小人共享一个控制策略。两张图使用同一刻度，条形越长，每秒完成的总步数越多。每对只改变神经网络做决策和更新参数的设备，物理仿真始终在 CPU 上。</p>
<div class="grid">{charts}</div>
<aside><b>速度与步态要分开看</b>　每轮共采样 6,400 步。16 个环境时，每个小人连续采样 400 步。200 个环境时，每个小人只采样 32 步。每种配置只跑一次，接近的速度可能受后台负载影响。正式训练前，还需对比相同总步数下的行走距离、跌倒率和动作表现。</aside>
{details}
<footer>
<h2>如何读这些数据</h2>
<dl><dt>对照方式</dt><dd>16 组扩展测试加 4 组对照。每个速度变化都以同任务、同设备、本轮实测的 16 环境组为基准。为让 200 个环境与其他组都能均分样本，本轮统一使用 6,400 步，每批 256 个样本。上一轮每次采样 2,048 步，不能直接拼成同一条曲线。</dd>
<dt>计时范围</dt><dd>每组预热 6,400 步后，计时 20 轮，共 128,000 步，含仿真、采样和 PPO 更新。20 组合计 2,560,000 步，计时总和 {seconds:,.2f} 秒，未计入初始化和预热。</dd>
<dt>监控组号</dt><dd>第 1 至 10 组为二维，第 11 至 20 组为三维。奇数组使用 CPU，偶数组使用 GPU。环境数依次为 16、32、64、128、200。整轮测试依次运行各组。</dd>
<dt>运行设置</dt><dd>8 个仿真进程各管理 2、4、8、16 或 25 个环境。全部从头训练，随机种子 42，关闭渲染。策略和价值网络各有两层宽度为 64 的隐藏层，学习率 0.0003。每轮数据训练 10 遍，使用 1 个 PyTorch 计算线程。GPU 组使用 CUDA。</dd>
<dt>资源范围</dt><dd>资源约每秒采样一次，包含操作系统与其他应用。占用率和温度峰值仅反映采样时刻，可能漏掉短时波动。</dd></dl>
</footer></main></body></html>"""


CSS = """
*{box-sizing:border-box}
:root{--ink:#173347;--muted:#53697a;--line:#dce6eb;--paper:#fff}
html{background:#f1f5f7;color:var(--ink);font:15px/1.6 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
body,h1,h2,p,dl,dd{margin:0}main{max-width:1190px;margin:auto;padding:34px 24px}
header,article,section,footer{background:var(--paper);padding:23px 25px;border:1px solid var(--line);border-radius:16px}
header{color:#fff;background:linear-gradient(105deg,#132f43,#1d485d);padding:28px 32px;border:none}
.brand{color:#8ae7d7;font-weight:650;font-size:13px;letter-spacing:1px}
header p{color:#cae3ed;font-size:14px}h1{font-size:clamp(24px,4vw,34px);margin:5px 0}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;border-top:1px solid #ffffff3a;padding-top:16px;margin-top:16px;color:#dcecf5;font-size:14px}
.metrics strong{display:block;color:white;font-size:clamp(19px,2.5vw,25px);font-weight:650}
.guide{margin:19px auto 15px;color:#344d60}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
h2{font-size:20px}.line,.headline{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.line{justify-content:space-between}.sub,small{color:var(--muted);font-size:13px}
.headline{font-size:14px;margin:8px 0 2px}.headline strong{font-size:30px;line-height:1.3}
.cpu{--color:#006b64;--pale:#def6f0}.cuda{--color:#334fa2;--pale:#e8edff}
.tag{color:var(--color);background:var(--pale);font-size:13px;border-radius:16px;padding:4px 10px;margin-left:auto}
.chart{margin:17px 0 12px}.pair{border-top:1px solid var(--line);padding:9px 0;display:grid;align-items:center;grid-template-columns:46px 1fr;gap:12px}
.count{font-size:17px;font-weight:700;line-height:1.4;text-align:center}.count small{display:block;font-weight:500;font-size:12px}
.bar{display:grid;grid-template-columns:32px 1fr 75px;align-items:center;gap:8px;font-size:14px}
.bar span{color:var(--color);font-weight:700;font-size:12px}.bar b{text-align:right;font-weight:550}.bar .max{font-weight:780;color:var(--color)}
.track{background:#eef3f6;border-radius:3px}.track i{display:block;height:10px;background:var(--color);border-radius:3px}
.result{padding-top:12px;border-top:1px solid var(--line);font-weight:600;font-size:14px}
aside{border-left:3px solid #6190a5;padding:4px 14px;color:#365166;margin:18px 0 24px;font-size:14px}
.detail,footer{margin-top:18px}.scroll{margin-top:16px;overflow-x:auto}
table{width:100%;border-collapse:separate;border-spacing:0;white-space:nowrap;font-size:14px}
th,td{text-align:right;padding:9px 8px;border-bottom:1px solid #e0e8ed}th{background:#fff;font-weight:600}
thead th{font-size:13px;color:#365166;background:#f3f7fa}thead small{display:block;font-size:12px;font-weight:500}
th:first-child{position:sticky;left:0;text-align:left}tbody tr:nth-child(2n+1) :is(td,th){border-bottom-color:#f1f4f7}
.best :is(td,th){background:#e2f6ee}tbody tr:hover :is(td,th){background:#edf3fa}
.dot{display:inline-block;background:var(--color);margin-right:7px;width:8px;height:8px;border-radius:50%}
.num{color:#53697a;font-weight:500;margin-right:10px;font-size:.9em}.timing{font-size:13px;color:#425a6d;margin-top:10px}
.positive{color:#007364}.negative{color:#a43c19}
dl{display:grid;grid-template-columns:90px 1fr;gap:12px 20px;font-size:14px;margin-top:14px}
dt{font-weight:700}dd{color:#425a6d}
@media(max-width:850px){
main{padding:14px 10px}header,section,footer,article{padding:16px}.grid{grid-template-columns:1fr}
.metrics{grid-template-columns:1fr 1fr}.headline strong{font-size:26px}
.pair{grid-template-columns:34px 1fr;gap:8px}.bar{gap:6px;grid-template-columns:29px 1fr 68px;font-size:13px}
dl{grid-template-columns:1fr;gap:4px}dt{margin-top:6px}.tag{margin-left:0}}
@media print{
@page{size:A4 landscape;margin:9mm}
html{background:white;font-size:12px;print-color-adjust:exact;-webkit-print-color-adjust:exact}
main{padding:0;max-width:none}header,article,section,footer{padding:10px 18px}
h1{font-size:24px}h2{font-size:17px}.metrics{margin-top:9px;padding-top:9px}.metrics strong,.headline strong{font-size:20px}
.guide,aside{margin:10px 0;font-size:12px}.pair{padding:4px 0}.chart{margin:9px 0}.result{padding-top:6px}
.grid+.detail,aside+.detail{break-before:page;margin-top:0}.detail,footer{border:none;padding:0;margin-top:10px}
.scroll{margin-top:5px;overflow:visible}table,thead th,thead small,dl{font-size:11px}
th,td{padding:2px 7px}th:first-child{position:static}dl{gap:4px 10px;margin-top:5px}
}
"""

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = map(Path, sys.argv[1:])
    if src.resolve() == dst.resolve():
        sys.exit("输出路径不能与数据文件相同。")
    dst.write_text(report(load(src)), encoding="utf-8")
