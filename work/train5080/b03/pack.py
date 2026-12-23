from pathlib import Path
import hashlib,json,shutil,zipfile,datetime,statistics,math
from html.parser import HTMLParser
import metrics,report
base=Path(__file__).resolve().parent
dst=base.parents[2]/'outputs/Train5080'
src=base/'complete'
data=base/'verified/benchmarks.json'
groups=report.load(data)
rows=list(groups.values())
groups=metrics.prepare(rows,src/'results/benchmarks/b03')
metrics.summary(groups)
assert len(rows)==20 and sum(r['steps'] for r in rows)==2560000
lines=(src/'logs/progress.log').read_text().splitlines()
assert '[b03] 并行测试开始' in lines[0] and '[b02' not in '\n'.join(lines)
last=next(s for s in lines if '[b03] 20/20 基准测试已完成' in s)
wall=(datetime.datetime.strptime(last[:8],'%H:%M:%S')-datetime.datetime.strptime(lines[0][:8],'%H:%M:%S')).seconds
clock=sum(r['seconds'] for r in rows)
assert wall>clock and all(r['weights_changed'] and r['finite'] for r in rows)
assert sum(' 完成 ' in s for s in lines)==20
for r in rows:
    marker=f"[b03 {r['group']}] {r['env']} {r['device'].upper()} ×{r['n_envs']}"
    assert any(marker+f" 完成 {r['seconds']:.2f} 秒 | {r['fps']:,.0f} 步/秒" in s for s in lines)
print('Wall time',wall,'s, timed',clock,'s')
html=report.report(groups)
class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables=0
        self.tags=[]
        self.pts=[]
        self.temp=None
    def handle_starttag(self,tag,attrs):
        if tag in ('meta','br','hr','link'):return
        assert tag not in ('script','iframe','embed','object')
        self.tags.append(tag)
        if tag=='table':self.tables+=1
        if tag=='tr':self.temp=[]
    def handle_endtag(self,tag):
        assert self.tags.pop()==tag
        if tag=='tr':
            self.pts.append(' '.join(self.temp));self.temp=None
    def handle_data(self,text):
        if self.temp is not None:self.temp.append(text.strip())
check=Check()
check.feed(html)
assert not check.tags and check.tables==2 and len(check.pts)==22
for row in rows:
    assert any(f"{row['fps']:,.1f}" in s and f"{row['seconds']:.2f}" in s for s in check.pts)
print('HTML results and structure verified')
out=dst/'PPO-b03.html'
table=dst/'PPO-b03.csv'
monitor=dst/'Monitor-5080.txt'
out.write_text(html,encoding='utf8')
metrics.export(groups,table)
shutil.copyfile(base/'monitor.txt',monitor)
for item in [out,table,monitor]:item.chmod(0o600)
readme=base/'README.txt'
readme.write_text(f'''PPO 并行环境吞吐测试 b03
=========================
打开 PPO-b03.html 查看 CPU 和 GPU 并行对比，读取 PPO-b03.csv 查看全部数据。Monitor-5080.txt 包含 Mac 和 Windows 监控命令。
从启动到完成约 {wall//60} 分 {wall%60} 秒，其中计时环节合计 {clock:.2f} 秒。20 组共计时 2,560,000 个环境步，另有预热 128,000 步。各组依次执行。4 组为本轮 16 环境对照，16 组为新配置。每组重新初始化，未保存策略，未启动正式训练。

方法
----
Gymnasium Walker2d-v5 和 Humanoid-v5，MuJoCo 默认环境，关闭渲染，Stable-Baselines3 PPO。物理仿真固定使用 8 个子进程，每个进程管理 2、4、8、16 或 25 个独立环境。使用 CPU 或 CUDA 处理策略推理和更新。策略和价值网络分别有两个宽度 64 的隐藏层，学习率 0.0003，随机种子 42，PyTorch 计算线程数为 1。
每轮总步数固定为 6,400，能同时整除 16、32、64、128、200 和小批量大小 256。每轮训练数据遍历 10 次。预热一轮后，对 20 个完整轮次计时。每组同样有 5,000 次小批量更新。16 环境对照已经重测。上轮 b02 使用 2,048 步，不能直接把两轮速度变化全部归因于环境数。
每组只跑一次。每个环境在两次策略更新之间依次提供 400、200、100、50 或 32 步。只测吞吐量，不评估走姿、收敛或稳定性。CPU 与 GPU 组仿真设备相同。每个任务的最快组只代表本次测试和所测规模，不能外推原视频或其他架构的性能。

指标与校验
----------
速度为计时步数除以总秒数，含采样、仿真、通信、记录与 PPO 更新，预热和环境启动不计。每百万步时间为按测速线性推算，未含评估、录像与保存。速度变化百分比以同任务同设备的本轮 16 环境组为参照。CSV 的百分数为百分比数值。每轮速度 P25、中位数、P75 由 20 个单轮速度计算。CSV 最后四列是按顺序每 32,000 步一段的总步/秒，属同次测试内部的波动，不是独立重复实验。
资源采样约每秒一次，整机读数包含其他程序。CPU 平均值从第二次采样起算。整机显存和 PyTorch 记录的 CUDA 张量分配峰值统计口径不同。程序校验了策略参数均为有限值且发生变化。TensorBoard 每组 20 个速度记录与相应计时数据进行了逐一核对。
summary/ 保存结构化汇总，results/benchmarks/b03/ 保存原始逐轮计时和采样，logs/benchmark/b03/ 保存 TensorBoard 事件，logs/progress.log 为本轮日志，时间为 Windows 当地时间。experiments/ 含三个测试脚本，运行环境版本见 requirements-lock.txt。SHA256SUMS.txt 可检查文件完整性。
''',encoding='utf8')
files={q.relative_to(src).as_posix():q for q in src.rglob('*') if q.is_file() and q.relative_to(src).as_posix()!='results/benchmarks/b03/progress.log'}
assert len([n for n in files if 'tfevents' in n])==20
assert len([n for n in files if n.endswith('.json')])==21
assert len([n for n in files if n.endswith('.py')])==3
files.update({f.name:f for f in [out,table,monitor,readme]})
files.update({'summary/'+f.name:f for f in (base/'verified').glob('benchmarks.*')})
h=lambda b:hashlib.sha256(b).hexdigest()
archive=dst/'PPO-b03-records.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as pack:
    for key,f in sorted(files.items()):pack.write(f,'PPO-b03/'+key)
    pack.writestr('PPO-b03/SHA256SUMS.txt',''.join(h(f.read_bytes())+'  '+key+'\n' for key,f in sorted(files.items())))
archive.chmod(0o600)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)+1
    for line in z.read('PPO-b03/SHA256SUMS.txt').decode().splitlines():
        sha,key=line.split('  ',1)
        assert h(z.read('PPO-b03/'+key))==sha
print('Archive',len(files),'files verified')
