台式机 PPO 复测 b02
====================
请打开 PPO-b02.html 查看 32 GB 内存下的 16 组结果，或用表格软件打开 PPO-b02.csv。Monitor-5080.txt 提供两台电脑的监控命令。
本轮识别到两条各 16 GiB 的内存，Windows 可管理 31.13 GiB。每种配置只测一次，测量值可能受后台负载影响。
b02 共 16 组，从任务开始到写入完成日志约 9 分 19 秒，含启动和预热。计时环节合计 471.39 秒，共 1,048,576 个环境步。每组单独预热 2,048 步，计时 65,536 步。未保留策略权重，未启动正式训练。这次测试只评估指定工作负载的吞吐与资源占用，不能替代内存稳定性测试。
CSV 中百分比按数值显示，1 代表 1%。环境数为同时采样的环境总数。子进程数为 0 表示在主进程内仿真。CUDA 组仅把策略运算交给 GPU，两组的物理仿真都在 CPU 上进行。

文件说明
--------
summary/ 含本次测速的汇总 JSON、CSV 和内存识别记录。
results/benchmarks/b02/ 含各组原始 JSON 和文件指纹。iterations 为每次更新的计时，samples 为约每秒一次的整机资源采样。CPU 均值跳过第一条采样。显存用量包含其他程序，PyTorch 的显存峰值单独列出。时间戳 time_utc 是每组计时起点，使用 UTC。
logs/progress.log 仅保留本轮进度，时间采用 Windows 当地时间。logs/benchmark/b02/ 为 TensorBoard 原始事件数据。
experiments/ 包含测量源码，requirements-lock.txt 为 Windows 上锁定的版本。SHA256SUMS.txt 提供包内文件的校验值。
