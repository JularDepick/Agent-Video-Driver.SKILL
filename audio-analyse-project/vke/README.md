# vke 音频分析工程

面向短视频创作者的 BGM 节奏分析与使用资产包。以抖音“Vibe知识大赏 / 知识的小曲 / 开智小曲”绑定曲目 `we-never.mp3` 为对象, 提供话题生态调研、同类视频 BGM 卡点规律、风格特征与制作方式分析、逐拍鼓点标注、选段与卡点使用指南, 以及可复现的分析脚本与证据数据。

## 音频来源与约定

- 规范音频位置: [we-never.mp3](../../agent-video-driver/templates/vke/bgm/we-never.mp3)。
- 本工程 `audio/` 目录允许保留本地 MP3 副本, 该目录与 `*.mp3` 均由本工程 `.gitignore` 忽略, 不进入仓库提交。
- 脚本默认从上述模板路径读取音频, 可通过环境变量 `BGM_SRC` 临时覆盖。
- 跨音频分析工程通用工具位于 [`../scripts/`](../scripts/README.md), 本工程只做相对路径链接与导入, 不在 `scripts/` 内复制通用脚本。

## 共享通用脚本

本工程 `scripts/` 只存放 vke 专属脚本: `analyze_audio.py` 与 `build_package.py`。它们使用的跨工程通用能力通过相对路径链接到 [`../scripts/`](../scripts/README.md), 源码只在上层共享目录维护一份:

- [共享脚本总览与用法](../scripts/README.md)
- [audio_io.py](../scripts/audio_io.py): BGM 路径解析, MP3 解码, WAV 读取与哈希
- [audio_features.py](../scripts/audio_features.py): STFT, 频带能量, 频谱通量, Mel 起音与节拍特征
- [beat_grid.py](../scripts/beat_grid.py): 节拍圆周拟合与网格参数精修
- [artifact_zip.py](../scripts/artifact_zip.py): 资产包组装, zip 构建与清单哈希校验

`analyze_audio.py` 直接导入 `audio_io`, `audio_features` 与 `beat_grid`; `build_package.py` 直接导入 `artifact_zip`; 仓库中本工程 `scripts/` 目录不保存这些通用模块副本。

## 工程结构

```text
vke/
├── .gitignore                  # 本工程忽略规则(音频副本, temp, release, 缓存)
├── AGENTS.md                   # Agent 开发协作守则
├── AGENTS.project.md           # 项目信息文档
├── README.md                   # 本文件
├── audio/                      # 本地 MP3 副本(本工程 .gitignore 忽略, 不入库)
├── analysis/                   # 已提交的分析证据数据与图表
│   ├── README.md               # 数据清单, 字段说明与格式口径
│   ├── beats.csv               # 301 拍逐拍时间
│   ├── drum_hits.csv           # 1157 条鼓件事件
│   ├── bar_features.csv        # 76 小节特征
│   ├── segments.json           # 分段, 关键点, 静音缺口
│   ├── summary.json            # 全局指标汇总
│   └── figures/                # 5 张分析图表(overview, bar-structure, drum-pattern, zoom-bars-9-12, breakdown)
├── docs/                       # 交付文档
│   ├── audio-rhythm-analysis.md
│   ├── douyin-topic-ecosystem.md
│   ├── bgm-beat-sync-patterns.md
│   ├── douyin-style-production.md
│   ├── we-never-beat-segments.md
│   └── we-never-usage-guide.md
├── scripts/
│   ├── README.md               # 本工程脚本说明
│   ├── analyze_audio.py        # 可复现分析脚本
│   └── build_package.py        # 资产包组装与校验脚本
├── release/                    # 打包输出(git 忽略)
└── temp/                       # 临时文件与缓存(git 忽略)
```

## 文档导航

按推荐阅读顺序, 通过以下有序链接导读:

1. [音频鼓点与节奏分析报告](./docs/audio-rhythm-analysis.md): 这首音频的节拍、鼓组、速度、调性与结构是什么。
2. [抖音话题生态调研报告](./docs/douyin-topic-ecosystem.md): Vibe知识大赏、知识的小曲、开智小曲是什么, 话题数据、背景、BGM 绑定原因、视频风格与意义。
3. [同类视频BGM与卡点特征报告](./docs/bgm-beat-sync-patterns.md): 这类视频的 BGM 怎么用, 卡点习惯与视频节奏有什么规律。
4. [抖音风格与制作分析](./docs/douyin-style-production.md): 同类短片的视觉、版式、字幕、动效、叙事、标题钩子与账号识别度, 以及工具链、流程、卡点、音效与发布运营, 附模板口径与真实同类的对照。
5. [WeNever鼓点卡点分段标注](./docs/we-never-beat-segments.md): 逐秒、逐小节、逐拍的鼓点、卡点、分段与鼓型图谱。
6. [WeNever使用指南](./docs/we-never-usage-guide.md): 不同片段适合什么内容与场景, 怎么剪、怎么卡点、怎么混音。

## 核心结论速览

- 曲目: `We Never`, 荷兰制作人 Hi Noise 于 2020 年 1 月发行; 2026 年 9 月底起被抖音科技运营团队选中并推广, 10 月起以“开智小曲 / Vibe知识大赏(开智小曲)”之名成为知识动画的固定 BGM。
- 音频原件: 44.1 kHz 立体声 MP3, 128 kbps, 容器时长 159.92 秒, 解码后 159.895 秒, MD5 `828fd2d20c04d5099fed1c3b4045c453`。
- 速度与网格: **112.91 BPM**, 4/4 拍; 单拍 **0.5314 秒**, 单小节 **2.1256 秒**, 十六分 **0.1329 秒**, 听感半速约 56.45 BPM。
- 拍网格: 第 k 拍 = `0.4136 + 0.531408 × k` 秒; 第 m 小节重拍 = `-0.1178 + 2.125632 × (m-1)` 秒。
- 分段(76 小节): A 前奏律动 0.000-10.510 秒 → B 前奏抽高频与蓄力 10.510-16.887 秒 → C 主律动 A1 16.887-76.405 秒 → D 间奏与第二次蓄力 76.405-93.410 秒 → E 主律动 A2 93.410-157.179 秒 → F 尾韵 157.179-159.895 秒。
- 两个 Drop: **16.887 秒**(第 9 小节)、**93.410 秒**(第 45 小节); 两个静音缺口: 16.626-16.867 秒、93.172-93.417 秒; 五个填充小节: 第 16、30、52、66、74 小节。
- 鼓型核心: 拍手/军鼓固定在每小节第 3 拍; 底鼓集中在每小节前半, 按 A/B 型两小节交替; 踩镲走八分骨架加十六分碎拍。
- 响度与调性: -13.5 LUFS, 真峰值 -1.2 dBFS; 色度拟合 F 大调(0.936), 呈明亮偏忧郁色彩。
- 话题生态: `#Vibe知识大赏` 由抖音科技在 2026 年 9 月底发起, 2026-10-22 约 5.1 万人参与、11.7 亿次播放, 2026-12-06 达 75.1 亿次, 2026-12-14 报道超过 80 亿次; `#开智小曲` 自 10 月中旬扩散为固定 BGM 标签。

## 使用

在 `audio-analyse-project/vke/` 根目录执行:

```bash
# 重新生成 analysis/ 下全部数据与图表
python3 scripts/analyze_audio.py

# 重新组装资产包并校验, 输出到 release/
python3 scripts/build_package.py
```

分析脚本依赖 Python 3.12, NumPy 1.26, SciPy 1.17, Matplotlib 3.11 与 ffmpeg / ffprobe(Windows 下需将 ffmpeg/ffprobe 加入 PATH, 命令行可用 Git Bash 或 WSL); 通用能力见 [`../scripts/README.md`](../scripts/README.md), 本工程不复制共享实现; 所有路径以本工程根目录为基准使用相对路径。

## 版权说明

[we-never.mp3](../../agent-video-driver/templates/vke/bgm/we-never.mp3) 为原始音频, 仅作节奏分析与学习研究用途; 曲目版权归原权利人所有。公开传播或商业使用请通过抖音官方曲库或权利人授权渠道确认。