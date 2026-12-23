"""Render local measured PPO runs as one self-contained HTML document.

Usage: python3 make_bench_report.py measurements.json report.html [conditions.txt]
"""
from collections import defaultdict
from html import escape
import json
import math
from pathlib import Path
from statistics import median
import sys


def number(x):
    if x is None:
        return "—"
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def estimate(steps, fps):
    seconds = steps / fps
    if seconds >= 3600:
        return number(seconds / 3600) + " 小时"
    if seconds >= 60:
        return number(seconds / 60) + " 分钟"
    return number(seconds) + " 秒"


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def read_groups(data):
    if not isinstance(data, list) or not data:
        raise ValueError("请输入至少一条已完成的基准测试记录。")
    groups = defaultdict(lambda: defaultdict(list))
    for i, row in enumerate(data, 1):
        if not isinstance(row, dict) or not all(
            isinstance(row.get(k), str) and row[k].strip() for k in ("env", "device")
        ):
            raise ValueError(f"第 {i} 条缺少环境或设备名称。")
        for key in ("n_envs", "steps", "seconds", "fps"):
            if not positive(row.get(key)) or (key in ("n_envs", "steps") and int(row[key]) != row[key]):
                raise ValueError(f"第 {i} 条的 {key} 无效。")
        dev = row["device"].strip().upper()
        groups[row["env"].strip()][dev, int(row["n_envs"])].append(row)
    return groups


def ranked(groups):
    scores = [(median(r["fps"] for r in runs), cfg, runs) for cfg, runs in groups.items()]
    return sorted(scores, key=lambda item: (-item[0], item[1]))


def color(device):
    return "cpu" if device == "CPU" else "cuda" if device.startswith("CUDA") else "other"


def config(cfg):
    dev, n = cfg
    return f'<span class="device {color(dev)}">{escape(dev)}</span> <span class="count">× {n}</span>'


def summary(idx, name, ranking):
    best, cfg, _ = ranking[0]
    tied = sum(score == best for score, _, _ in ranking)
    labels = (f'{tied} 组并列' if tied > 1 else config(cfg))
    return f"""<a class="card" href="#env{idx}">
        <div class="row"><h2>{escape(name)}</h2><span class="jump">查看数据 ↓</span></div>
        <div class="best"><b>{number(best)}</b> 步/秒</div>
        <div class="row"><span>本次最高中位速度</span><strong>{labels}</strong></div>
    </a>"""


METRICS = [
    ("steps", "步数", "环境步"),
    ("seconds", "耗时", "秒"),
    ("fps", "吞吐量", "步/秒"),
    ("cpu_avg", "CPU 均值", "%"),
    ("ram_peak_pct", "内存峰值", "%"),
    ("ram_min_avail_gib", "最低可用", "内存 GiB"),
    ("gpu_util_max", "GPU 峰值", "%"),
    ("gpu_peak_mib", "显存峰值", "MiB"),
    ("gpu_temp_max", "GPU 最高温", "°C"),
]


def resources(groups):
    header = "".join(f'<th scope="col">{label}<small>{unit}</small></th>' for _, label, unit in METRICS)
    lines = []
    for cfg, runs in sorted(groups.items()):
        for i, run in enumerate(runs, 1):
            label = escape(str(run.get("run") or i))
            cells = []
            for key, _, _ in METRICS:
                x = run.get(key)
                if x is not None and (type(x) not in (float, int) or not math.isfinite(x)):
                    raise ValueError(f"采样指标 {key} 需要数字或 null。")
                cells.append(f"<td>{number(x)}</td>")
            lines.append(f'<tr><th scope="row">{config(cfg)}</th><td class="trial">{label}</td>'
                         + "".join(cells) + "</tr>")
    return f"""<div class="scroll" tabindex="0" role="region" aria-label="各轮资源记录">
    <table class="resources">
    <thead><tr><th scope="col">设备 × 环境数</th><th scope="col">轮次</th>{header}</tr></thead>
    <tbody>{''.join(lines)}</tbody></table></div>"""


def env_block(idx, name, ranking, groups):
    best = ranking[0][0]
    rows = []
    last = None
    for pos, (rate, cfg, runs) in enumerate(ranking, 1):
        if last != rate:
            place = pos
            last = rate
        ratio = rate / best * 100
        estimates = "".join(f"<td>{estimate(s, rate)}</td>" for s in (1_000_000, 5_000_000, 10_000_000))
        rows.append(f"""<tr class="{'winner' if place == 1 else ''}">
        <th scope="row"><span class="pos">{place:02d}</span>{config(cfg)}</th>
        <td>{len(runs)}</td>
        <td><div class="bar"><div class="track" aria-hidden="true">
        <div class="fill {color(cfg[0])}" style="width:{ratio:.2f}%"></div></div>
        <strong>{number(rate)}</strong></div></td>{estimates}</tr>""")
    return f"""<section id="env{idx}" class="panel">
        <header class="row"><h2><span class="index">{idx:02d}</span>{escape(name)}</h2>
        <span class="meta">{len(groups)} 种配置 · {sum(map(len, groups.values()))} 次测量</span></header>
        <h3>训练吞吐量与预计用时</h3>
        <p class="hint">按每种配置的实测速度中位数排序。条形长度以此环境的最高中位速度为 100%。</p>
        <div class="scroll" tabindex="0" role="region" aria-label="训练吞吐量与预计用时">
        <table class="rates"><thead><tr>
        <th scope="col">设备 × 环境数</th><th scope="col">轮数</th>
        <th scope="col">中位速度 · 步/秒</th><th scope="col">100 万步</th>
        <th scope="col">500 万步</th><th scope="col">1,000 万步</th>
        </tr></thead><tbody>{''.join(rows)}</tbody></table></div>
        <h3>逐轮测量记录</h3>
        <p class="hint">CPU、GPU、显存和内存为整机采样，包含其他程序。峰值取采样最大值，可能漏掉短暂波动。横线表示缺少采样。</p>
        {resources(groups)}
    </section>"""


CSS = """
*{box-sizing:border-box}
:root{--ink:#132a40;--muted:#51667a;--line:#dbe4ec;--teal:#00736b;--blue:#3455c7}
html{background:#f2f6fa;color:var(--ink);font:15px/1.6 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
body,h1,h2,h3,p{margin:0}main{max-width:1180px;margin:auto;padding:40px 24px 32px}
.row,.bar{display:flex;align-items:center;justify-content:space-between;gap:12px}.row{flex-wrap:wrap}
.intro,.panel,.card,.notes{border-radius:16px;padding:26px 30px}
.intro{color:#fff;background:#132d48;position:relative;overflow:hidden}
.intro::after{content:"";position:absolute;inset:0 0 0 auto;width:25%;background:repeating-linear-gradient(120deg,transparent 0 16px,#7decd31c 16px 19px);mask-image:linear-gradient(to right,transparent,black)}
.intro>*{position:relative;z-index:1}.eyebrow{color:#76e4d1;font-size:12px;font-weight:700;letter-spacing:2px}
h1{font-size:clamp(25px,4vw,36px);margin:6px 0}h2{font-size:21px}h3{margin:22px 0 3px;font-size:17px}
.intro p{color:#e1ebf7}.overview{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:16px;margin:16px 0}
.panel,.card,.notes{border:1px solid var(--line);background:white}
.card{padding:20px 26px;text-decoration:none;display:block;color:var(--ink)}
.card:hover,.card:focus-visible{border-color:var(--teal)}
.card h2{font-size:18px}.card .row:last-child,.meta,.hint,.notes,.best{color:var(--muted);font-size:14px}
.jump{font-size:13px;color:var(--teal)}.best{margin:6px 0}.best b{font-size:32px;line-height:1.3;color:var(--ink)}
.panel{margin-top:20px;scroll-margin-top:15px}.panel header{padding-bottom:14px;border-bottom:1px solid var(--line)}
.index{font:700 15px/1.5 ui-monospace,monospace;color:var(--teal);margin-right:12px}
.notes{padding:18px 26px}.notes h2{font-size:16px;color:var(--ink);margin-bottom:6px}.notes p{white-space:pre-wrap;overflow-wrap:anywhere}
.scroll{overflow-x:auto;margin-top:12px}table{width:100%;min-width:840px;border-collapse:separate;border-spacing:0;font-size:14px;white-space:nowrap}
th,td{text-align:right;padding:9px 10px;border-bottom:1px solid #e7edf3}
th:first-child{text-align:left;position:sticky;left:0;z-index:1}
th{background:white}th,td strong{font-weight:600}thead th{color:var(--muted);font-size:13px;background:#f4f7fb}
tbody tr:hover>*{background:#f7f9fc}.winner>*{background:#eef9f6}
.pos{display:inline-block;margin-right:12px;color:var(--muted);font-size:12px}.count{color:var(--ink)}
.cpu{--accent:var(--teal)}.cuda{--accent:var(--blue)}.other{--accent:#72548a}
.device{color:var(--accent);font-weight:700}.rates th:nth-child(3){width:35%}
.bar strong{min-width:76px}.track{flex:1;background:#dee6ef;border-radius:3px;height:12px;min-width:128px}
.fill{height:100%;background:var(--accent);border-radius:3px}
.resources{font-size:13px;min-width:925px}.resources th,.resources td{padding:8px 6px}.resources small{font-size:11px;display:block;font-weight:400}
.trial{white-space:normal;overflow-wrap:anywhere;max-width:98px;font-size:12px}
footer{padding:18px 4px;color:var(--muted);font-size:13px}
@media(max-width:680px){main{padding:14px 10px}.intro,.panel,.card,.notes{padding:16px}.overview{gap:10px}h2{font-size:18px}.panel header{gap:2px}.panel{margin-top:12px}.hint{font-size:13px}.pos{margin-right:6px}}
@media print{@page{size:A4 landscape;margin:10mm}html{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}main{padding:0;max-width:none}.panel{break-before:page;margin:0;padding:0;border:0}.panel header{padding-bottom:4px}.scroll{overflow:visible;margin-top:6px}table,.resources{min-width:0;font-size:11px}.resources th,.resources td,th,td{padding:4px}h3{font-size:14px;margin-top:12px}.hint,thead th{font-size:11px}.jump{display:none}tr{break-inside:avoid}th:first-child{position:static}}
"""


def render(data, conditions=""):
    groups = read_groups(data)
    cards, sections = [], []
    for idx, (name, configs) in enumerate(groups.items(), 1):
        ranking = ranked(configs)
        cards.append(summary(idx, name, ranking))
        sections.append(env_block(idx, name, ranking, configs))
    notes = (f'<aside class="notes"><h2>测试条件</h2><p>{escape(conditions.strip())}</p></aside>'
             if conditions.strip() else "")
    total = sum(int(row["steps"]) for row in data)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PPO 训练性能实测</title><style>{CSS}</style></head><body><main>
<header class="intro"><div class="eyebrow">MUJOCO &nbsp; / &nbsp; PPO</div>
<h1>训练性能实测</h1><p>{len(groups)} 个仿真环境 · {len(data)} 次测量 · 共计 {total:,} 个计时环境步</p></header>
<div class="overview">{''.join(cards)}</div>{notes}
{''.join(sections)}
<footer>吞吐量按每秒完成的环境步数统计，多个环境的步数合计。预计时间按目标步数除以中位速度计算，仅适用于相同设置。
另行评估、录像、保存和重试会增加总耗时。速度排名无法说明策略效果，单轮测量也无法确定波动范围。</footer>
</main></body></html>"""


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    records = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    note = Path(sys.argv[3]).read_text(encoding="utf-8-sig") if len(sys.argv) == 4 else ""
    Path(sys.argv[2]).write_text(render(records, note), encoding="utf-8")
