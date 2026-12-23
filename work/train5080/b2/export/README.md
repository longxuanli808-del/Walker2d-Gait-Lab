# B2 视频导出

仅处理训练机已采集的评估动作，不运行训练。导出脚本使用项目目录内的独立 Node、Canvas 和 FFmpeg。机器为 Apple Silicon Mac，使用 Python 3.12 或更新版本。

从项目根目录执行下列命令。将 INPUT_DIR 换成包含 state.json 和 clip-步数.json 的目录，将 OUTPUT_DIR 换成这次训练独有的输出目录。

```sh
python3 work/train5080/b2/export/movies.py --input INPUT_DIR --art work/train5080/b2/player/art.js --output OUTPUT_DIR
```

只处理本地已有、且状态文件中已列出的里程碑。每段视频与输入文件的帧数、帧率相同。角标显示训练步数、当前评估回合与即时水平速度。计划中的七段视频到齐后自动合并为 B2-journey.mp4。视频是 1280×720 H.264。每段写完后先逐帧解码核对帧数，通过后再发布。重复运行会跳过同名成品，不会重做旧版本，修改画面后请使用新输出目录。

更换工作目录时可以在本脚本所在目录重建依赖。

```sh
python3 -m pip install --isolated --target ./packages --only-binary=:all: imageio-ffmpeg==0.8.2
python3 get_canvas.py
python3 get_node.py
```

scratch 中只存放导出器开发测试用的数据，未使用实验记录，不能作为训练结果。
