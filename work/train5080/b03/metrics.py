from pathlib import Path
import statistics,sys,json,csv,math

base=Path(__file__).resolve().parent
tasks=['Walker2d-v5','Humanoid-v5']
counts=[16,32,64,128,200]
devices=('cpu','cuda')

def prepare(records,src):
    groups={(r['env'],r['n_envs'],r['device']):r for r in records}
    assert len(groups)==len(records)
    for (env,n,dev),r in groups.items():
        path=src/f"{env}_{dev}_{n}.json"
        it=json.loads(path.read_text())['iterations']
        assert len(it)==20 and it[-1]['steps']==128000
        deltas=[s['elapsed']-p for s,p in zip(it,[0.0]+[v['elapsed'] for v in it[:-1]])]
        assert all(x>0 for x in deltas)
        rates=[6400/x for x in deltas]
        q1,q2,q3=statistics.quantiles(rates,n=4,method='inclusive')
        sub=[32000/sum(deltas[j:j+5]) for j in range(0,20,5)]
        assert math.isclose(statistics.harmonic_mean(sub), r['fps'],rel_tol=1e-6)
        r.update(q1=q1,q2=q2,q3=q3,quarter_rates=sub,
                 gain=(r['fps']/groups[env,16,dev]['fps']-1)*100,
                 update_share=100*r['update_total_seconds']/r['seconds'],
                 minutes_per_million=1e6/(r['fps']*60))
    return groups

def summary(groups):
    for task in tasks:
        for device in devices:
            by_device=sorted((r for (env,n,d),r in groups.items() if (task,device)==(env,d)),key=lambda r:r['fps'],reverse=True)
            if not by_device:continue
            r=by_device[0]
            print(task,device,'best',r['n_envs'],f"{r['fps']:.3f} steps/s gain {r['gain']:.2f}% update {r['update_share']:.1f}% 1M {r['minutes_per_million']:.3f}min")
            if len(by_device)>1:
                b=by_device[1]
                print('  second',b['n_envs'],'lead %.2f%%'%((r['fps']/b['fps']-1)*100))
            for x in by_device:
                print(" ",x['n_envs'], round(x['fps']), 'quartile blocks', [round(y) for y in x['quarter_rates']],f"update {x['update_total_seconds']:.2f}s rest {x['other_total_seconds']:.2f}s")
        for n in counts:
            if (task,n,'cuda') in groups:
                cpu,gpu=[groups[task,n,d] for d in devices]
                print('  ',n,'CPU/CUDA',round(cpu['fps']/gpu['fps'],3))
    rows=list(groups.values())
    if rows:
        print('RAM peak%',max(r['ram_peak_pct'] for r in rows),'min available',min(r['ram_min_avail_gib'] for r in rows),'peak MiB',max(r['gpu_peak_mib'] for r in rows),'peak GPU temp',max(r['gpu_temp_max'] for r in rows),'samples',sum(r['num_samples'] for r in rows))
def export(groups,dst):
    fields=['组号','任务','策略计算','并行环境数','物理仿真子进程数','每个子进程的环境数','每个环境每轮步数','总计时步数','耗时(秒)','速度(步/秒)','相对同设备16环境速度变化(%)','同环境数CPU速度/GPU速度','按实测速度每百万步预计分钟','策略更新耗时(秒)','更新占比(%)','采样与其他耗时(秒)','整机CPU平均占用(%)','整机内存峰值(%)','最低可用内存(GiB)','GPU占用峰值(%)','整机显存峰值(MiB)','最高GPU温度(°C)','PyTorch显存分配峰值(MiB)','每轮速度P25','每轮速度中位数','每轮速度P75','前25%速度','第二段25%速度','第三段25%速度','最后25%速度']
    assert len(groups)==20
    with dst.open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(fields)
        for env in tasks:
            for n in counts:
                ratio=groups[env,n,'cpu']['fps']/groups[env,n,'cuda']['fps']
                for d in devices:
                    r=groups[env,n,d]
                    row=[r['group'].split('/')[0],env,d.upper(),n,r['workers'],r['envs_per_worker'],r['steps_per_env_per_rollout'],r['steps'],r['seconds'],r['fps'],r['gain'],ratio,r['minutes_per_million'],r['update_total_seconds'],r['update_share'],r['other_total_seconds'],r['cpu_avg'],r['ram_peak_pct'],r['ram_min_avail_gib'],r['gpu_util_max'],r['gpu_peak_mib'],r['gpu_temp_max'],r['torch_alloc_mib'],r['q1'],r['q2'],r['q3'],*r['quarter_rates']]
                    assert len(row)==len(fields)
                    out.writerow([round(x,5) if isinstance(x,float) else x for x in row])
    with dst.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.reader(f))
        assert len(rows)==21 and rows[0]==fields
        for i,row in enumerate(rows[1:],1):
            assert len(row)==len(fields) and int(row[0])==i
            assert math.isclose(float(row[9]),groups[row[1],int(row[3]),row[2].lower()]['fps'],abs_tol=1e-5)
if __name__=='__main__':
    src=base/sys.argv[1]/'results/benchmarks/b03'
    rows=json.loads((base/('verified' if sys.argv[1]=='complete' else 'review')/'benchmarks.json').read_text())
    summary(prepare(rows,src))
