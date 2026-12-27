# scripts 说明

> 本目录保存 whatif 音频分析工程专属的分析与文档校验脚本。输入为模板目录中的 `../../agent-video-driver/templates/whatif/bgm/electrosouls.mp3`; 解码 PCM 缓存写入 `temp/` (临时目录, 不进入版本库), 派生数据直接写入 `analysis/` 并随仓库保存。跨音频分析工程通用工具位于 [`../../scripts/`](../../scripts/README.md)。所有脚本以自身路径定位项目根目录, 可在任意工作目录下调用, 无硬编码绝对路径。

## 一、环境依赖

| 依赖 | 用途 |
|:---:|:---:|
| bash | 串联预处理与流水线 |
| ffmpeg, ffprobe | 解码 MP3, 读取元数据与响度 |
| Python 3 | 运行分析脚本 |
| numpy, scipy | 浮点数组运算, STFT 与信号处理 |

Windows 下经 Git Bash 或 WSL 执行 `.sh` 脚本; 原生 PowerShell 不能直接运行 bash 流水线。

## 二、一键复现

```bash
bash scripts/run_pipeline.sh
```

流水线依次执行: 解码, 探索特征, 节拍拟合, 相位检查, 节奏瞬态, 网格拟合, 逐八分格特征, 节奏型扫描, 底鼓检查, 事件提取, 结构扫描, 报告数据汇总, 文档校验。仅校验文档时可单独运行:

```bash
python3 scripts/lint_docs.py
```

## 三、脚本清单

| 顺序 | 脚本 | 输入 | 输出 | 说明 |
|:---:|:---:|:---:|:---:|:---:|
| 1 | `prepare_audio.sh` | `../../agent-video-driver/templates/whatif/bgm/electrosouls.mp3` | `temp/mono22k.f32`, `temp/stereo44k.f32` | 调用共享 `audio_io.py` 解码为单声道 22.05 kHz 与双声道 44.1 kHz 的 f32le |
| 2 | `explore_audio.py` | `temp/mono22k.f32` | `analysis/features.npz` | 速度候选, 频段与通量特征 |
| 3 | `tempo_fit.py` | `analysis/features.npz` | `analysis/env.npz` | 节拍周期与相位拟合 |
| 4 | `phase_inspect.py` | `analysis/env.npz`, `analysis/features.npz` | 仅终端输出 | 拍点相位人工核对 |
| 5 | `rhythm_inspect.py` | `temp/stereo44k.f32` | `analysis/onsets_hi.npz` | 底鼓, 军鼓, 踩镲高频瞬态提取 |
| 6 | `grid_fit.py` | `analysis/onsets_hi.npz` | `analysis/grid.npz` | 八分网格原点与周期精修 |
| 7 | `beat_features.py` | `temp/stereo44k.f32`, `analysis/grid.npz` | `analysis/beat_eighths.csv`, `analysis/rms10ms.npz` | 867 个八分格特征与 10 ms 包络 |
| 8 | `pattern_scan.py` | `analysis/onsets_hi.npz`, `analysis/grid.npz` | `analysis/eighth_drums.npz` | 八分格鼓组模式扫描 |
| 9 | `kick_pattern.py` | `temp/stereo44k.f32`, `analysis/grid.npz`, `analysis/rms10ms.npz` | `analysis/subkick.npy` | 主段底鼓模式检查 |
| 10 | `events.py` | `analysis/rms10ms.npz` | `analysis/state_segments.json` | 静默, 跳变, 门控等状态段提取 |
| 11 | `structure_scan.py` | `analysis/features.npz` | 仅终端输出 | 逐秒结构粗扫 |
| 12 | `build_report_data.py` | `analysis/beat_eighths.csv`, `analysis/rms10ms.npz` | `analysis/sections.json`, `analysis/bar_table.md` | 26 个子段统计与 108 行逐小节表 |
| 13 | `lint_docs.py` | `docs/*.md`, `AGENTS.project.md`, `README.md`, `scripts/README.md` | 终端校验结果 | 调用共享 `doc_lint.py` 检查标点, emoji, 禁忌词, 表格格式 |
| 附加 | `run_pipeline.sh` | 无 | 串联上述步骤 | 按顺序执行 1 至 13 |

## 四、读数口径

- 时间以解码后音频零点为基准, 单位为秒; 网格原点 0.000361 s, 小节长 2.21564 s。
- 低频指 20-200 Hz, 高频指 2500 Hz 以上, 占比分母为 20 Hz-11 kHz 总能量。
- 电平为 10 ms 帧时域 RMS 换算的 dBFS 均值; 静默段可达 -180 dBFS 的数字下限。
- 节拍参数为 108.32 BPM, 4/4 拍; 若替换模板 BGM 或通过 `BGM_SRC` 更换音频, 上述数值与 [音频节奏分析](../docs/audio-rhythm-analysis.md), [卡点标注与分段](../docs/beat-annotations-and-segments.md) 需要重新生成与核对。

## 五、注意

- `temp/` 仅放解码后的 PCM 缓存, 体积大且可重建, 不进入版本库; `analysis/` 下的 CSV, JSON, NPY 为解析脚本生成的入库中间数据。
- `build_report_data.py` 只刷新 `analysis/bar_table.md` 与 `analysis/sections.json`, 不直接改写 `docs/beat-annotations-and-segments.md`; 音频更换后需人工同步报告表格。
- `lint_docs.py` 对 `AGENTS.md` 不做校验, 因其第一部守则按原文保留并豁免于本文档标点规则。
- 运行前先确认 `ffmpeg`, `numpy` 与 `scipy` 可用; 缺失时先补齐环境, 不跳过失败步骤或手工伪造数据。
