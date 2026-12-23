from pathlib import Path
import hashlib,ast,difflib
base=Path(__file__).resolve().parent
orig=base.parent/'project'/'experiments'
target=base/'experiments'
def derive(name, newname, changes):
    src=(orig/name).read_text()
    s=src
    for old,new in changes:
        assert s.count(old)==1,(name,old,s.count(old))
        s=s.replace(old,new)
    ast.parse(s)
    (target/newname).write_text(s)
    print(newname,hashlib.sha256(s.encode()).hexdigest())
derive('grouped_vec.py','grouped_vec_b03.py',[
    ('n in (4,8,16)', 'n in (16,32,64,128,200)')])
derive('ppo_bench.py','ppo_bench_b03.py',[
    ('ROLLOUT=2048','ROLLOUT=6400'),
    ('assert args.steps>=ROLLOUT and args.steps%ROLLOUT==0',"""assert args.steps==128000 and args.steps%ROLLOUT==0
    assert ROLLOUT%args.n==0 and ROLLOUT%256==0
    assert args.run=='b03'"""),
    ('from grouped_vec import make_vec','from grouped_vec_b03 import make_vec'),
    ('label=f\'[{args.group}]', 'label=f\'[b03 {args.group}]'),
    ('预热 2,048 步','预热 6,400 步'),
    ('choices=[1,4,8,16]','choices=[16,32,64,128,200]'),
    ('default=65536','default=128000'),
    ('if vm.available<650*2**20:', 'if vm.available<1500*2**20:'),
    ('Available RAM below 650 MiB', 'Available RAM below 1500 MiB')])
derive('run_throughput.py','run_scale_b03.py',[
    ('sixteen configurations','twenty configurations'),
    ('(1,4,8,16)','(16,32,64,128,200)'),
    ("default='b01'","default='b03'"),
    ("assert args.run.isalnum() and args.run.isascii()", "assert args.run=='b03'"),
    ("('experiments/ppo_bench.py','experiments/grouped_vec.py','requirements-lock.txt')","('experiments/ppo_bench_b03.py','experiments/grouped_vec_b03.py','experiments/run_scale_b03.py','requirements-lock.txt')"),
    ("else:info.write_text(json.dumps(manifest,indent=2),encoding='utf-8')","""else:
            info.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
            note('[b03] 并行测试开始，16 组新配置和 4 组对照。每组预热 6,400 步，计时 128,000 步。')"""),
    ('n,65536,True,True','n,128000,True,True'),
    ('available>2200','available>4500'),('under 2200','under 4500'),
    ("'experiments/ppo_bench.py'", "'experiments/ppo_bench_b03.py'"),
    ("+'/16'","+'/20'"),
    ('16/16 基准测试已完成','[b03] 20/20 基准测试已完成')])
for n in (16,32,64,128,200):
    assert 6400%n==0 and n%8==0 and 6400%256==0
    print('env',n,'steps / env',6400//n,'env / process',n//8)
