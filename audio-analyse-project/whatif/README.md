# whatif 音频分析工程

> 抖音「假如」类架空推演视频 BGM 资产分析与使用指南。以 `electrosouls.mp3` 为核心, 交付六份专项 Markdown 报告、可复现的分析脚本与协作守则文档。

## 音频来源与约定

- 规范音频位置: [electrosouls.mp3](../../agent-video-driver/templates/whatif/bgm/electrosouls.mp3)。
- 本工程 `audio/` 目录允许保留本地 MP3 副本, 该目录与 `*.mp3` 均由本工程 `.gitignore` 忽略, 不进入仓库提交。
- 脚本默认从上述模板路径读取音频, 可通过环境变量 `BGM_SRC` 临时覆盖。
- 跨音频分析工程通用工具位于 [`../scripts/`](../scripts/README.md), 本工程只做相对路径链接与导入, 不在 `scripts/` 内复制通用脚本。

## 共享通用脚本

本工程 `scripts/` 只存放 whatif 专属分析脚本及面向本工程的文档校验入口, 不存放跨工程通用脚本。脚本使用的共享能力通过相对路径链接到 [`../scripts/`](../scripts/README.md), 通用实现只在上层共享目录维护一份:

- [共享脚本总览与用法](../scripts/README.md)
- [audio_io.py](../scripts/audio_io.py): BGM 路径解析, MP3 解码, PCM 读取与哈希
- [audio_features.py](../scripts/audio_features.py): STFT, 频带能量, 频谱通量, 时域 RMS 包络与节拍特征
- [beat_grid.py](../scripts/beat_grid.py): 起音峰检测, 相位直方图与八分网格拟合
- [doc_lint.py](../scripts/doc_lint.py): Markdown 标点, emoji 与表格格式校验

`prepare_audio.sh`, `explore_audio.py`, `tempo_fit.py`, `rhythm_inspect.py`, `grid_fit.py`, `beat_features.py`, `pattern_scan.py`, `kick_pattern.py` 直接调用 `audio_io`, `audio_features` 或 `beat_grid`; `lint_docs.py` 调用 `doc_lint`; 仓库中本工程 `scripts/` 目录不保存这些通用模块副本。

## 一、资产清单

| 路径 | 说明 |
|:---:|:---:|
| [electrosouls.mp3](../../agent-video-driver/templates/whatif/bgm/electrosouls.mp3) | 规范音频位置, 保持字节级未修改 |
| [docs/audio-rhythm-analysis.md](./docs/audio-rhythm-analysis.md) | 音频元数据, 响度, 节拍网格, 频谱, 节奏型与宏观结构实测 |
| [docs/douyin-topic-research.md](./docs/douyin-topic-research.md) | 「假如系列 BGM」「假如欧洲突然统一」「假如2026年的中国回到1949」三话题样本, 背景, 成因与影响 |
| [docs/bgm-beat-sync-patterns.md](./docs/bgm-beat-sync-patterns.md) | 该类视频的 BGM 特征, 卡点层级, 视频节奏与版式规律 |
| [docs/beat-annotations-and-segments.md](./docs/beat-annotations-and-segments.md) | 本曲 8 个宏观段, 26 个子段, 46 个关键事件, 108 小节逐小节标注 |
| [docs/douyin-style-and-production.md](./docs/douyin-style-and-production.md) | 同类视频风格特征与制作方式证据化整理, 模板口径与真实样本对照及差距 |
| [docs/usage-guide.md](./docs/usage-guide.md) | 分段选用, 内容配方, 卡点法则, 字幕与混音规范 |
| [scripts/README.md](./scripts/README.md) | 脚本清单, 环境依赖与一键复现说明 |
| `scripts/*.py`, `scripts/*.sh` | 12 个 Python 分析或校验脚本, 2 个 bash 预处理与流水线脚本 |
| [analysis/README.md](./analysis/README.md) | 解析脚本生成的中间数据清单, 字段说明与调研底稿导读 |
| `analysis/*.csv`, `analysis/*.json`, `analysis/*.md` | 逐八分格特征表, 子段统计, 逐小节表, 响度与网格汇总等入库派生数据 |
| `analysis/*.npz`, `analysis/*.npy` | 可重建的原始特征二进制, 由 `run_pipeline.sh` 从规范 BGM 重新生成, 已纳入 `.gitignore` 不入库 |
| `analysis/research/` | 2026-12-21 话题调研底稿与检索记录 |
| [AGENTS.md](./AGENTS.md) | 开发协作守则, 第二部已迁移至 `AGENTS.project.md` |
| [AGENTS.project.md](./AGENTS.project.md) | 由守则第二部迁移并启用的项目信息文档 |
| [README.md](./README.md) | 本导航文档 |

本工程不保留独立交付 zip; 解析脚本生成的派生数据与调研底稿随仓库保存在 `analysis/`; `temp/` 是临时工作目录, 存放可重建的 PCM 解码缓存与脚本运行中间产物, 默认纳入 `.gitignore`。

## 二、音频原件信息

| 项目 | 数值 |
|:---:|:---:|
| 文件名 | electrosouls.mp3 |
| 文件大小 | 3,841,247 字节 |
| 格式 | MP3, 44.1 kHz, 双声道, 128 kb/s, ID3v2.4 |
| 解码后时长 | 240.039 s (4:00.04) |
| MD5 | fdcdf83433fc1c01501ff9c83172b45e |
| SHA256 | 5065f0034b71aeaffba1a2f92c72976ea1b084acac8a1eb7e2efdc37249a4f71 |
| 实测速度 | 108.32 BPM, 4/4 拍, 四分 0.55391 s, 小节 2.21564 s, 网格原点 0.000361 s |
| 响度 | -13.4 LUFS, LRA 6.4 LU, True peak -4.3 dBFS |
| 版本判定 | 原曲 ELECTROSOULS (Hardx / NX!ZE) 的降速降调母带, 速比 0.853; 文件标签未写明具体版本名 |

## 三、关键结论速览

- 全曲为严格网格化的电子硬曲: 四拍底鼓加八分踩镲, 无摇摆, 段落切换全部落在整数小节线。
- 结构为多轮「蓄力-爆发-抽离-再爆发」: 8 个宏观段, 26 个子段, 三次抽离段与两次静默式留白。
- 必卡落点: 8.86 s 第一记落点, 以及 46.53, 99.70, 130.72, 146.23, 183.90, 194.98, 217.13, 234.86 s 八个 S 级爆发或回归落点。
- 特殊剪辑材料: 4 组四连整拍门控 (128.53, 137.40, 181.69, 190.56 s), 10 处末拍休止, 1.95 s 数码静默 (230.49-232.44 s), 239.50 s 硬切收尾。
- 成片适配: 16:9 横屏 164 至 172 s 标准推演片可直接取 8.86-239.50 s 或 46.53-217.13 s; 竖屏短片可用 15 s, 30 s, 45 至 60 s, 90 s 方案, 详见 [音频使用指南](./docs/usage-guide.md)。
- 话题结论: 「假如系列 BGM」的事实指向是 ELECTROSOULS 的 Slowed 或降调版, 别称从「墨水游戏の小曲」迁移为「假如の小曲」; 「假如欧洲突然统一」集中在 2026-12-18 前后; 「假如2026年的中国回到1949」没有同名视频, 实际对应回到 1840 至 1942 节点与「1949 来到 2026」两个方向的话题族。

## 四、报告导航

按默认顺序, 通过以下有序链接导读:

1. [音频鼓点与节奏解析](./docs/audio-rhythm-analysis.md): 元数据, 方法口径, 节拍公式, 频谱与响度, 节奏型, 宏观结构, 结论; 适合想了解音频测量依据的读者。
2. [抖音话题调研](./docs/douyin-topic-research.md): 三话题样本表, 标题与标签公式, 生态时间线, 成因, BGM 绑定原因, 风险与合规; 适合想选题与判断热点的读者。
3. [BGM 与卡点习惯](./docs/bgm-beat-sync-patterns.md): 曲目事实, BGM 内容特征, 卡点层级, 视频节奏, 版式规范, 对使用本曲的启示; 适合想复刻本类视频节奏的读者。
4. [卡点标注与分段](./docs/beat-annotations-and-segments.md): 读法约定, 拍点公式, 26 段总表, 46 个关键事件表, 108 小节逐小节表, 剪辑速查; 适合正在剪辑或打点的读者。
5. [抖音风格与制作](./docs/douyin-style-and-production.md): 同类视频风格特征与制作方式证据化整理, 模板既定口径与真实样本对照及差距, 事实与推断边界; 适合要复刻本类视频形态的读者。
6. [音频使用指南](./docs/usage-guide.md): 适用范围, 26 段选用建议, 170 s 等内容配方, 卡点法则, 字幕, 混音, 版权, 常见错误; 适合要把本曲用于成片的读者。

推荐阅读顺序: 先读 [音频使用指南](./docs/usage-guide.md) 的工作结论与 [卡点标注与分段](./docs/beat-annotations-and-segments.md) 的第六节速查, 需要依据时回查 [音频鼓点与节奏解析](./docs/audio-rhythm-analysis.md) 与 [BGM 与卡点习惯](./docs/bgm-beat-sync-patterns.md), 选题判断看 [抖音话题调研](./docs/douyin-topic-research.md)。

## 五、目录结构

```text
whatif/
├── .gitignore                 # 本工程忽略规则(音频副本, temp, 缓存)
├── AGENTS.md                  # 开发协作守则, 第二部仅保留标题与迁移目标导读
├── AGENTS.project.md          # 迁移启用后的项目信息文档
├── README.md                  # 本文件
├── analysis/                  # 解析脚本生成的中间数据与调研底稿
│   ├── README.md              # 数据清单, 字段说明与复现口径
│   ├── bar_table.md
│   ├── beat_eighths.csv
│   ├── section_table.md
│   ├── sections.json
│   ├── loudness.json
│   ├── state_segments.json
│   ├── grid_summary.json      # 流水线生成的网格汇总 JSON, 随仓库入库
│   ├── *.npz / *.npy           # 可重建特征二进制, git 忽略, 不入库
│   └── research/              # 话题调研底稿
├── docs/
│   ├── audio-rhythm-analysis.md
│   ├── douyin-topic-research.md
│   ├── bgm-beat-sync-patterns.md
│   ├── beat-annotations-and-segments.md
│   ├── douyin-style-and-production.md
│   └── usage-guide.md
├── scripts/
│   ├── README.md              # 脚本清单, 依赖与复现说明
│   ├── prepare_audio.sh       # 解码规范 MP3 为分析用 PCM
│   ├── run_pipeline.sh        # 一键复现完整分析流程
│   ├── explore_audio.py
│   ├── tempo_fit.py
│   ├── phase_inspect.py
│   ├── rhythm_inspect.py
│   ├── grid_fit.py
│   ├── beat_features.py
│   ├── pattern_scan.py
│   ├── kick_pattern.py
│   ├── events.py
│   ├── structure_scan.py
│   ├── build_report_data.py
│   └── lint_docs.py
└── temp/                      # 可重建的 PCM 缓存与脚本运行中间产物(git 忽略)
```

## 六、使用约定与合规提示

- 音乐权利归 Hardx, NX!ZE 与厂牌 broke 等权利人所有; 发布时优先使用平台音乐库同款或取得授权, 片尾可署名「配乐: Hardx / NX!ZE《ELECTROSOULS》」, 不要声称为原创。
- 该曲的别称「假如の小曲」「墨水游戏の小曲」并非唯一指代, 检索或挂载音乐时以 ELECTROSOULS 为准。
- 架空历史, 地图推演类内容按平台要求标注「虚构演绎」「AI 生成」等标签, 片内保留虚构角标与片尾免责页; 涉及中国疆域的地图以国家标准地图为准。
- 本资产包内平台点赞, 评论, 视频链接为 2026-12-21 检索快照, 会随时间变化。

## 七、守则文档说明

- `AGENTS.md` 依据用户上传版本原样保留第一部十二章守则, 第二部「项目信息模板」全部内容已迁入 `AGENTS.project.md`, 原文件只保留第二部标题与迁移目标导读。
- `AGENTS.project.md` 已启用, 启用章节: 概述, 技术栈, 目录结构, 设计细节, 辅助脚本; 其余章节保持关闭并保留模板定义。
- 模板版本为 `v0.3.0`; 本音频分析工程随主工程仓库入库, `AGENTS.md` 系列文档不加入忽略列表。
- 文档格式已通过 `scripts/lint_docs.py` 校验: 无全角括号, 逗号, 分号, 无 emoji, 表格分隔行统一 `|:---:|`, 各表列数一致。

## 八、研究口径说明

- 音频数据来自项目内 `scripts/` 对规范音频的只读分析, 全程未改动源文件。
- 抖音话题数据来自站内视频检索, 单条视频解析 (文案, 语音转写, 抽帧) 与公开网页检索三种工具; 报告中对事实与推断分别标注。
- 精确短语「假如欧洲突然统一」「假如2026年的中国回到1949」未检索到外部网页专题报道, 相关结论以站内样本与调研底稿为依据, 已在 [抖音话题调研](./docs/douyin-topic-research.md) 第十一节列明局限。

## 九、脚本与复现

- 环境依赖: bash, ffmpeg 与 ffprobe, Python 3, numpy, scipy。Windows 下经 Git Bash 或 WSL 执行 `.sh` 脚本; 原生 PowerShell 不能直接运行 bash 流水线。
- 一键复现: 在 `whatif/` 根目录执行 `bash scripts/run_pipeline.sh`, 流程为解码规范 MP3 到 `temp/`, 计算音频特征与节拍网格并直接写入 `analysis/`, 生成 26 个子段统计与 108 行逐小节表, 最后执行文档校验; 逐小节表位于 `analysis/bar_table.md`, 逐段统计位于 `analysis/sections.json`。
- 单独校验文档: 执行 `python3 scripts/lint_docs.py`, 检查范围包括六份报告, `AGENTS.project.md`, `README.md`, `scripts/README.md`。
- 所有脚本按自身路径定位项目根目录, 只使用相对路径 [`../scripts/`](../scripts/README.md), `../.../templates/whatif/bgm/`, `temp/` 与 `analysis/`, 无硬编码绝对路径; 解码 PCM 缓存写入 `temp/`, 解析脚本生成的入库派生数据写入 `analysis/`。
- 脚本作用与输入输出详见 [`scripts/README.md`](./scripts/README.md); 共享通用脚本用法见 [`../scripts/README.md`](../scripts/README.md)。