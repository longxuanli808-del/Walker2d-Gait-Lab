"""Create the paired comparison and b02 evidence packet only after verification."""
from pathlib import Path
import csv, json, zipfile, hashlib, shutil, statistics
from datetime import datetime
import compare

base = Path(__file__).resolve().parent
dst = base.parents[2]/'outputs/Train5080'
src = base/'complete'
old = base.parent/'bench'
a_file = old/'verified/benchmarks.json'
b_file = base/'verified/benchmarks.json'
assert dst.is_dir() and src.is_dir()
a = compare.read(a_file, 'b01')
b = compare.read(b_file, 'b02')
keys = sorted(compare.KEYS, key=lambda k: int(b[k]['group'].split('/')[0]))
for k in keys:
    assert all(a[k][x] == b[k][x] for x in ['group','workers','env','device','n_envs',*compare.FIXED])
for x in ['requirements-lock.txt','experiments/ppo_bench.py','experiments/grouped_vec.py','experiments/run_throughput.py']:
    assert (src/x).read_bytes()==(old/'complete'/x).read_bytes()
logs=(src/'logs/progress.log').read_text().splitlines()
assert '[b02] 32 GiB' in logs[0] and '[b01]' not in '\n'.join(logs)
assert len([s for s in logs if ' 完成 ' in s and '步/秒' in s])==16
start=datetime.strptime(logs[0][:8],'%H:%M:%S')
end=datetime.strptime(next(s for s in logs if '16/16 基准测试已完成' in s)[:8],'%H:%M:%S')
elapsed=(end-start).seconds
assert elapsed>=sum(r['seconds'] for r in b.values()) - 1
report=dst/'PPO-b02-vs-b01.html'
table=dst/'PPO-b02-vs-b01.csv'
monitor=dst/'Monitor-5080.txt'
html=compare.report(a,b)
assert html.count('class="bars"')==16 and html.count('<table')==6
assert html.count('<tr')==html.count('</tr>') and '<script' not in html
for r in b.values():
    assert compare.fmt(r['fps']) in html
report.write_text(html,encoding='utf-8')
shutil.copyfile(base/'monitor.txt',monitor)
fields=['组号','任务','策略设备','并行环境数','仿真子进程数','计时总步数/组','预热步数/组','b01 速度 (步/秒)','b02 速度 (步/秒)','速度变化 (%)','b01 耗时 (秒)','b02 耗时 (秒)','耗时差 (秒)','耗时变化 (%)']
metrics=[('ram_min_avail_gib','最低可用内存 (GiB)'),('ram_peak_pct','整机内存占用峰值 (%)'),('cpu_avg','整机CPU均值 (%)'),('gpu_util_max','GPU利用率峰值 (%)'),('gpu_peak_mib','整机显存峰值 (MiB)'),('gpu_temp_max','GPU最高温 (°C)'),('torch_alloc_mib','PyTorch显存分配峰值 (MiB)'),('update_total_seconds','更新总耗时 (秒)'),('other_total_seconds','采样及其他耗时 (秒)')]
fields+=[s+' '+name for x,name in metrics for s in ['b01','b02']]
with table.open('w',encoding='utf-8-sig',newline='') as f:
    out=csv.writer(f)
    out.writerow(fields)
    for k in keys:
        ra,rb=a[k],b[k]
        data=[rb['group'].split('/')[0],k[0],k[1].upper(),k[2],rb['workers'],rb['steps'],rb['warmup'],ra['fps'],rb['fps'],compare.change(ra,rb),ra['seconds'],rb['seconds'],rb['seconds']-ra['seconds'],compare.change(ra,rb,'seconds')]
        data+=[r[x] for x,name in metrics for r in [ra,rb]]
        assert len(data)==len(fields)
        out.writerow([round(x,5) if isinstance(x,float) else x for x in data])
with table.open('r',encoding='utf-8-sig',newline='') as f:
    imported=list(csv.DictReader(f))
    assert len(imported)==16
    for k,r in zip(keys,imported):
        assert abs(float(r[fields[9]])-compare.change(a[k],b[k]))<1e-5
for file in [report,table,monitor]:
    file.chmod(0o600)
    print(file.name,hashlib.sha256(file.read_bytes()).hexdigest())
print('elapsed',elapsed,'s')
for data in (a,b):
    print('groups',len(data),'total steps',sum(r['steps'] for r in data.values()),'timed s',sum(r['seconds'] for r in data.values()),'samples',sum(r['num_samples'] for r in data.values()))
    print('sysRAM peak %',max(r['ram_peak_pct'] for r in data.values()),'min avail GiB',min(r['ram_min_avail_gib'] for r in data.values()),'GPU peak MiB',max(r['gpu_peak_mib'] for r in data.values()),'GPU temp peak',max(r['gpu_temp_max'] for r in data.values()))
for env in compare.TASKS:
    for dev in compare.DEVICES:
        k=compare.fastest(b,env,dev)
        print(k,'old',a[k]['fps'],'new',b[k]['fps'],'%change',compare.change(a[k],b[k]),'1M minutes',1e6/b[k]['fps']/60)
changes=[compare.change(a[k],b[k]) for k in keys]
print('speed %change median',statistics.median(changes),'improvements',sum(x>0 for x in changes))
print('total timing change %',100*(sum(x['seconds'] for x in b.values())/sum(x['seconds'] for x in a.values())-1))
readme=base/'README.txt'
readme.write_text(f'''台式机 PPO 复测 b02
====================
请先打开 PPO-b02-vs-b01.html 查看两轮对比。可在浏览器离线阅读，也可用表格软件打开同名 CSV。Monitor-5080.txt 是两台机器的实时监控命令。
b01 识别到 1 条 16 GiB，b02 识别到 2 条各 16 GiB。两次的程序文件和依赖锁一致。每组每轮只测一次，其他应用的活动、处理器频率等也可能变化，不能把差异全部归因于内存。
b02 共 16 组，从任务开始到写入完成日志约 {elapsed//60} 分 {elapsed%60} 秒，含启动和预热。计时环节合计 {sum(x['seconds'] for x in b.values()):.2f} 秒，共 1,048,576 个环境步。每组单独预热 2,048 步，计时 65,536 步。未保留策略权重，未启动正式训练。这次测试只评估指定工作负载的吞吐与资源占用，不能替代内存稳定性测试。
CSV 中百分比按数值显示，1 代表 1%。速度变化与耗时变化均按 (b02 / b01 − 1) × 100 计算。环境数为同时采样的环境总数。子进程数为 0 表示在主进程内仿真。CUDA 组仅把策略运算交给 GPU，两组的物理仿真都在 CPU 上进行。

文件说明
--------
summary/ 含两轮的汇总 JSON、b02 单轮 CSV 及两轮内存识别结果。
results/benchmarks/b02/ 含各组原始 JSON 和文件指纹。iterations 为每次更新的计时，samples 为约每秒一次的整机资源采样。CPU 均值跳过第一条采样。显存用量包含其他程序，PyTorch 的显存峰值单独列出。时间戳 time_utc 是每组计时起点，使用 UTC。
logs/progress.log 仅保留本轮进度，时间采用 Windows 当地时间。logs/benchmark/b02/ 为 TensorBoard 原始事件数据。
experiments/ 包含测量源码，requirements-lock.txt 为 Windows 上锁定的版本。SHA256SUMS.txt 提供包内文件的校验值。
''',encoding='utf-8')
extra={report.name:report,table.name:table,monitor.name:monitor,'README.txt':readme,'summary/b01.json':a_file,'summary/b02.json':b_file,'summary/b02.csv':base/'verified/benchmarks.csv','summary/b01-memory.txt':old/'memory.txt','summary/b02-memory.txt':base/'memory.txt'}
files={q.relative_to(src).as_posix():q for q in src.rglob('*') if q.is_file() and q.relative_to(src).as_posix()!='results/benchmarks/b02/progress.log'}
files.update(extra)
assert len([s for s in files if 'tfevents' in s])==16
assert len([s for s in files if s.startswith('results/') and s.endswith('.json')])==17
z=dst/'PPO-b02-records.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as pack:
    for name,f in sorted(files.items()):pack.write(f,'PPO-b02/'+name)
    pack.writestr('PPO-b02/SHA256SUMS.txt',''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+name+'\n' for name,f in sorted(files.items())))
z.chmod(0o600)
with zipfile.ZipFile(z) as pack:
    assert pack.testzip() is None and len(pack.namelist())==len(files)+1
    for line in pack.read('PPO-b02/SHA256SUMS.txt').decode().splitlines():
        sha,key=line.split('  ',1)
        assert hashlib.sha256(pack.read('PPO-b02/'+key)).hexdigest()==sha
    print(z,len(files),'files OK')
