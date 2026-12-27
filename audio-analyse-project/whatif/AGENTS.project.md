# AGENTS.project.md

> 本文档由 [AGENTS.md](./AGENTS.md) 第二部「项目信息模板」(模板版本 `v0.3.0`) 全部迁移而来, 与 [AGENTS.md](./AGENTS.md) 同目录。自迁移起, 项目信息与各章节启用状态只在本文档维护, [AGENTS.md](./AGENTS.md) 第二部只保留标题与迁移目标导读。
> 本文件随主工程仓库完整入库, 不加入 `.gitignore`。

## 模板使用说明

- **启用规则**: 全部章节模板默认关闭,仅在用户明确要求或审计确认确有需要时启用。
- **迁移与拆分**: 启用时,将对应章节模板单独迁移拆分进 `AGENTS.project.md`,本文件不填充项目实际信息。
- **链接要求**: 迁移目标须以相对链接形式列于第二部开头,即 `[AGENTS.project.md](./AGENTS.project.md)`;迁移后各章节内容只在 `AGENTS.project.md` 内维护。
- **语法约定**: 段落的行内代码块内容可能混合路径匹配、参数匹配、变量匹配、正则匹配等语法,需区分理解;例如 `~/` 表示工作目录,`<...>` 表示参数或变量,`(...)?` 表示内容正则匹配存在或不存在。

## 模板章节总览

- **概述**(已启用): 项目概述信息;项目最新状态变化时自主更新。
- **技术栈**(已启用): 记录项目技术栈;技术栈变化时自主更新并告知用户。
- **架构**(关闭): 记录前后端架构、服务架构;架构变化时自主更新并告知用户。
- **目录结构**(已启用): 记录工作目录树形图结构;目录结构变化时自主更新并告知用户。
- **工作流程**(关闭): 记录项目产物运行时的工作流程;按需启用,有需要或用户指定时补充次要流程或分支。
- **开发时配置文件**(关闭): 记录影响项目核心功能的配置文件列表;配置变动时维护。
- **设计细节**(已启用): 记录可个性化修改但不影响核心功能的设计细节;设计细节变动时维护。
- **版本号索引**(关闭): 记录当前版本号;版本号迭代后更新。
- **快捷命令**(关闭): 记录 Agent 开发时使用的命令;按项目实际需求选择性补充。
- **辅助脚本**(已启用): 记录工作目录 `scripts?/` 内的辅助脚本;按需启用、按需撰写。
- **GitHub Actions 工作流**(关闭): 记录 `.github/workflows/` 内的规范化工作流配置;用户明确指出有对应需求时才启用。
- **通用维护**: 各章节在 `AGENTS.project.md` 中启用后,内容发生变化时按上述所列时机自主更新并告知用户,另有说明者除外。

## 各章节模板

> 以下为各模板定义,原模板全部默认关闭;已迁移至本文档并按需启用, [AGENTS.md](./AGENTS.md) 不保留模板正文。

### 概述(已启用)

- 项目名称: `whatif`
- 项目简称: `whatif`
- 项目定位: 抖音「假如」类架空推演视频的 BGM 资产分析与使用指南项目。以用户上传的 `electrosouls.mp3` 为核心音频, 实测节拍与段落, 调研「假如系列 BGM」「假如欧洲突然统一」「假如2026年的中国回到1949」相关话题, 给出可直接照用的卡点位置、分段与混音规范。
- 核心产物: `docs/` 下 6 份专项 Markdown 报告, 原始音频 `agent-video-driver/templates/whatif/bgm/electrosouls.mp3`, 可复现的分析与校验脚本 `scripts/`, 解析脚本生成的中间数据与调研底稿 `analysis/`, 守则文档 `AGENTS.md`, 本文档 `AGENTS.project.md` 与导航 `README.md`。
- 事实口径: 音频数值来自项目内 `scripts/` 的实测; 平台数据为 2026-12-21 抖音与公开网页检索快照; 报告中事实与推断分别标注。
- 当前状态: 6 份报告, 守则迁移, 派生数据与调研底稿归档已完成。

### 技术栈(已启用)

| 类别 | 内容 | 用途 |
|:---:|:---:|:---:|
| 音频分析 | Python 3, numpy, scipy | 解码采样, STFT, 10 ms 包络, 节拍拟合, 段落统计 |
| 音频工具 | ffmpeg, ffprobe | 格式解码, 响度测量, 元数据读取 |
| 调研 | 抖音视频搜索, 单条视频解析, 公开网页搜索 | 话题样本采集, ASR 与抽帧观察, 背景资料 |
| 文档 | Markdown, Mermaid | 报告撰写与结构图 |

### 架构(关闭)

> 主要指前后端架构、服务架构。
>
> 本项目为离线文档与资产项目, 不涉及前后端与服务架构, 保持关闭。

### 目录结构(已启用)

> 指工作目录的树形图结构文本,默认采用 `src/` 源码结构;具体结构以本段落具体值和项目状态优先。

```text
whatif/
├── .gitignore                 # 本工程 git 忽略规则
├── AGENTS.md                  # 开发协作守则, 第二部已迁移至 AGENTS.project.md
├── AGENTS.project.md          # 项目信息与章节启用状态
├── README.md                  # 资产包导航与文件清单
├── analysis/
│   ├── README.md              # 数据清单, 字段说明与复现口径
│   ├── bar_table.md           # 108 行逐小节标注表
│   ├── beat_eighths.csv       # 867 行逐八分格特征主表
│   ├── eighth_drums.npz       # 逐八分格鼓点判定
│   ├── env.npz                # 节拍拟合包络
│   ├── features.npz           # 频带通量与频谱特征
│   ├── grid.npz               # 节拍网格参数
│   ├── onsets_hi.npz          # 高频瞬态包络
│   ├── rms10ms.npz            # 10 ms 时域 RMS 包络
│   ├── section_table.md       # 子段总表中间稿
│   ├── sections.json          # 26 个子段统计
│   ├── loudness.json          # 响度, LRA 与真峰实测
│   ├── state_segments.json    # 状态段序列
│   ├── grid_summary.json      # 流水线生成的网格汇总 JSON, 随仓库入库
│   ├── subkick.npy            # 低频子带底鼓强度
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
│   ├── explore_audio.py       # 速度候选与频谱特征
│   ├── tempo_fit.py           # 节拍周期与相位拟合
│   ├── phase_inspect.py       # 拍点相位核对
│   ├── rhythm_inspect.py      # 高频瞬态与鼓组提取
│   ├── grid_fit.py            # 八分网格精修
│   ├── beat_features.py       # 逐八分格特征与 10 ms 包络
│   ├── pattern_scan.py        # 节奏型扫描
│   ├── kick_pattern.py        # 底鼓模式检查
│   ├── events.py              # 特殊事件时刻提取
│   ├── structure_scan.py      # 逐秒结构粗扫
│   ├── build_report_data.py   # 子段统计与逐小节表生成
│   └── lint_docs.py           # Markdown 文档格式校验
└── temp/                      # 可重建的 PCM 缓存与脚本运行中间产物(git 忽略)
```

### 工作流程(关闭)

> 指项目产物运行时的工作流程,一般只需给出主要流程及其分支;有需要或用户指定时可补充次要流程或分支。
>
> 本项目交付物为静态文档与音频资产, 无运行时流程, 保持关闭。

### 开发时配置文件(关闭)

> 指源码目录中影响项目核心功能的配置文件,例如 `package.json`、`config.ini`(如果有);只需给出具体文件列表和功能性说明,无需给出文件具体内容。
>
> 本项目无此类配置文件, 保持关闭。

### 设计细节(已启用)

- 产物命名: 文档使用英文 kebab-case 文件名, 不加前导编号; 阅读顺序由 `README.md` 的有序链接表达; 本工程不提交独立 zip 资产包。
- 工作目录: `<workspace>/whatif/`。
- 报告命名: `docs/<topic>.md`, 文件名不加前导编号; 一级标题保持中文主题, 文档内链接使用英文文件名。
- 章节编号: 文档内一级章节只用中文数字 `一、二、三、…`; 表格分隔行统一 `|:---:|`, 每行首尾加竖线。
- 标点约定: 括号, 逗号, 分号使用英文半角 `( ) , ;`, 英文逗号后不加空格, 英文冒号后加空格, 行末不加; 句号, 顿号, 书名号, 引号使用中文全角 `。、：？《》“”‘’`; 文档禁用 emoji。
- 音频口径: 低频指 20-200 Hz, 高频指 2500 Hz 以上, 频段占比以 20 Hz-11 kHz 总能量为分母; 电平为 10 ms 帧 dBFS 均值; 时间保留两位小数, 容差 ±0.03 s; BPM 取 108.32, 网格原点 0.000361 s, 小节长 2.21564 s。
- 音频源: 规范 BGM 位于主工程 `agent-video-driver/templates/whatif/bgm/electrosouls.mp3`; 本工程 `audio/` 允许保留本地 MP3 副本, 但 `audio/` 与 `*.mp3` 被本工程 `.gitignore` 忽略, 不提交入库。
- 资产内容: `docs/` 6 份报告, `scripts/` 全部脚本与 `scripts/README.md`, `analysis/` 派生数据, 调研底稿与说明, `AGENTS.md`, `AGENTS.project.md`, `README.md`; `temp/` 为临时目录, 存放可重建的 PCM 解码缓存与脚本运行中间产物, 默认纳入 `.gitignore`。
- 脚本运行约定: 在项目根目录执行 `bash scripts/run_pipeline.sh` 可复现分析流程; 所有脚本按自身路径定位项目根目录, 使用相对路径读取主工程模板 BGM, 不写硬编码绝对路径; 解码 PCM 缓存写入 `temp/`, 解析脚本生成的入库派生数据直接写入 `analysis/`; 通用逻辑通过相对路径链接与导入 [`../scripts/`](../scripts/README.md) 下的共享模块, 不在本工程 `scripts/` 内复制通用脚本。

### 版本号索引(关闭)

- 当前版本: `vx.x.x`

> 版本号中 `x` 表示十进制数,不限制位数,无前导0。
>
> 本项目未启用版本号管理, 保持关闭。

### 快捷命令(关闭)

> 指 Agent 开发时使用的命令,如安装依赖、热重载、构建产物、清理残留;需按项目实际需求选择性补充,并适配开发环境的命令行类型。

```text
```

### 辅助脚本(已启用)

> 指工作目录 `scripts?/` 文件夹内由 Agent 撰写并维护的脚本,按需撰写。其存在主要为补充 Agent 技能/工具能力的不足、减轻批量工作时的上下文负担、供 GitHub 工作流自动化调用。主要功能包括但不限于:
>
> - 测试与罗列可用的开发环境。
> - 执行快捷命令的组合和扩展。
> - 执行文件内容的检索与替换。
> - 获取与解析网络页面的内容。
> - 复制核心产物到发布包目录。
>
> 具体实现形式按开发环境决定: 简单任务一般用 `bat/cmd/bash` 脚本即可;复杂任务使用 Python 脚本(缺失 Python 环境时提醒用户建议安装)。文件夹名称冲突时选用备选名称之一: `assist-scripts?/`、`assist/`。

| 脚本 | 功能 |
|:---:|:---:|
| `scripts/prepare_audio.sh` | 用 ffmpeg 将原始 MP3 解码为 `temp/mono22k.f32` 与 `temp/stereo44k.f32` |
| `scripts/run_pipeline.sh` | 按顺序串联预处理, 特征, 网格, 统计, 校验全部步骤 |
| `scripts/explore_audio.py` | 速度候选与频谱特征探查, 输出 `analysis/features.npz` |
| `scripts/structure_scan.py` | 逐秒结构与频段扫描 |
| `scripts/tempo_fit.py` | 节拍周期拟合, 输出 `analysis/env.npz` |
| `scripts/phase_inspect.py` | 拍点相位检查 |
| `scripts/rhythm_inspect.py` | 高频瞬态与节奏型检查, 输出 `analysis/onsets_hi.npz` |
| `scripts/grid_fit.py` | 节拍网格拟合, 输出 `analysis/grid.npz` |
| `scripts/beat_features.py` | 逐八分格特征与 10 ms 包络统计, 输出 `analysis/beat_eighths.csv`, `analysis/rms10ms.npz` |
| `scripts/pattern_scan.py` | 节奏型与门控模式扫描, 输出 `analysis/eighth_drums.npz` |
| `scripts/kick_pattern.py` | 底鼓落点与频段分布检查, 输出 `analysis/subkick.npy` |
| `scripts/events.py` | 特殊事件时刻提取, 输出 `analysis/state_segments.json` |
| `scripts/build_report_data.py` | 汇总 26 个子段统计与逐小节表, 输出 `analysis/sections.json`, `analysis/bar_table.md` |
| `scripts/lint_docs.py` | 校验报告与项目文档的标点, emoji, 表格分隔行与禁用词 |

本工程 `scripts/` 只放 whatif 专属脚本, 不存放跨音频分析工程通用脚本。共享通用脚本通过相对路径链接导读, 通用实现只在 [`../scripts/`](../scripts/README.md) 维护一份:

- [共享脚本总览与用法](../scripts/README.md)
- [audio_io.py](../scripts/audio_io.py), [audio_features.py](../scripts/audio_features.py), [beat_grid.py](../scripts/beat_grid.py): 分析脚本通过相对路径导入
- [doc_lint.py](../scripts/doc_lint.py): 本工程 `scripts/lint_docs.py` 通过相对路径导入

### GitHub Actions 工作流(关闭)

> 指工作目录下与 `.git/` 并存的 `.github/workflows/` 目录,用于储存 GitHub 远程仓库的规范化工作流配置。仅在用户明确指出项目有如下需求(或部分需求)时时才启用(默认关闭):
>
> - 自动化构建并发布发行版(Releases): 在代码合并或打标签时自动构建产物并创建/更新 Release,同时上传构建产物。
> - 自动化触发部署(Deployments): 在特定条件(如推送到 `main` 分支)下自动触发部署至测试、预发布、生产环境,并回传部署状态。
> - 自动化打包与托管软件包(Packages): 构建成功后自动将项目打包为符合规范的格式(如 npm、Docker 镜像等),并推送至 GitHub Packages 进行版本管理。
> - 自动化执行辅助脚本: 在构建或部署前后执行脚本,动态调整目录结构、复制和移动文件,确保后续运行环境正确。
> - 自动化运行测试(单元/集成测试): 在代码推送或合并请求时自动运行测试并生成报告;测试失败则阻断后续构建和发布流程。
> - 自动化代码质量检查(Lint 与安全扫描): 构建前自动运行代码风格检查、静态分析及安全漏洞扫描,并阻断存在已知高危漏洞的交付物。
> - 自动化生成变更日志与更新文档: 在 Release 发布时按 Conventional Commits 规范自动生成 `CHANGELOG.md`,并自动构建、部署项目文档(如 GitHub Pages)至对应分支。
> - 自动化清理过期资源: 定期或每次发布后自动删除不再使用的旧 Release 预发布版本、过期包(Packages)版本与临时构建缓存,以节省存储空间。
>
> 除通用辅助脚本外,由 GitHub Actions 工作流调用的脚本应放在 `.github/scripts?/` 下,避免与项目的(辅助)脚本文件夹混淆。
>
> 本项目未启用 GitHub Actions, 保持关闭。
