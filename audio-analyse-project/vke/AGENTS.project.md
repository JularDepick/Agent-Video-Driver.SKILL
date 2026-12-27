# 项目信息文档

> 由 [AGENTS.md](./AGENTS.md) 第二部模板迁移并启用,模板版本 `v0.3.0`。以下章节按启用状态维护。

## 概述(已启用)

- 项目名称: vke
- 项目定位: 面向短视频创作者的 BGM 节奏分析与使用资产包
- 项目目标: 以音频 `agent-video-driver/templates/vke/bgm/we-never.mp3` 为对象,完成鼓点节奏解析、抖音“Vibe知识大赏 / 知识的小曲 / 开智小曲”话题生态调研、同类视频 BGM 与卡点规律总结、逐拍鼓点标注与分段、使用指导,并沉淀为可交付的 zip 资产包。
- 当前版本: `v1.0.0`
- 状态: 首版资产包已交付。

## 技术栈(已启用)

| 类别 | 名称 | 用途 |
|:---:|:---:|:---:|
| 语言 | Python 3.12 | 音频分析与数据处理 |
| 数值 | NumPy 1.26 | 矩阵与信号运算 |
| 科学计算 | SciPy 1.17 | STFT、峰值检测、滤波 |
| 可视化 | Matplotlib 3.11 | 波形、频谱与节奏图表 |
| 媒体 | FFmpeg / FFprobe | MP3 解码与元信息读取 |
| 打包 | zip | 资产包归档 |

## 架构(未启用)

本项目为文档与数据分析型工作区,无前后端服务架构。

## 目录结构(已启用)

```text
vke/
├── .gitignore                  # 本工程 git 忽略规则
├── AGENTS.md                   # Agent 开发协作守则(原样保留)
├── AGENTS.project.md           # 项目信息文档
├── README.md                   # 资产包总览
├── analysis/                   # 分析证据数据
│   ├── beats.csv               # 逐拍标注表
│   ├── bar_features.csv        # 逐小节特征表
│   ├── drum_hits.csv           # 鼓件事件表
│   ├── segments.json           # 分段与卡点数据
│   ├── summary.json            # 全局指标汇总
│   └── figures/                # 图表
├── docs/                       # 交付文档
├── release/                    # 打包输出(git 忽略)
├── scripts/
│   ├── README.md               # 脚本说明
│   ├── analyze_audio.py        # 可复现分析脚本
│   └── build_package.py        # 资产包组装脚本
└── temp/                       # 临时工作区(git 忽略)
```

## 工作流程(已启用)

1. 读取 `agent-video-driver/templates/vke/bgm/we-never.mp3`,用 FFmpeg 解码为 WAV 中间文件。
2. 运行 `scripts/analyze_audio.py`,输出逐拍表、鼓件表、分段数据与图表到 `analysis/`。
3. 依据证据数据撰写 `docs/` 下六份报告与指南。
4. 运行打包脚本,聚合资产包为 zip 并做完整性校验。

## 开发时配置文件(未启用)

无影响核心功能的配置文件。

## 设计细节(已启用)

- 资产包名称: `vke-we-never-bgm-package-v1.0.0`
- 资产包内根目录: `vke-we-never-bgm-package-v1.0.0/`
- 交付压缩包位置: `release/vke-we-never-bgm-package-v1.0.0.zip`
- 文档命名: 文件名使用英文 kebab-case, 不加前导编号; 阅读顺序由 `README.md` 的有序链接表达。
- 音频源: 规范 BGM 位于主工程 `agent-video-driver/templates/vke/bgm/we-never.mp3`; 本工程 `audio/` 允许保留本地 MP3 副本, 但 `audio/` 与 `*.mp3` 被本工程 `.gitignore` 忽略, 不提交入库。
- 分析脚本输出采用相对路径, 以本工程根目录为当前目录运行, 可通过 `BGM_SRC` 覆盖默认音频源。

## 版本号索引(已启用)

- 当前版本: `v1.0.0`

## 快捷命令(已启用)

```text
python3 scripts/analyze_audio.py
python3 scripts/build_package.py
```

## 辅助脚本(已启用)

本工程专属脚本只保存在本工程 `scripts/` 下, 跨工程通用脚本不复制到本工程:

- `scripts/analyze_audio.py`: 解析主工程模板中的规范 BGM, 完成节拍跟踪、鼓件检测、能量与结构特征计算, 输出 `analysis/` 下 CSV、JSON 与图表。
- `scripts/build_package.py`: 组装资产包目录并生成 zip, 校验原始音频哈希与包内文件清单。

共享通用脚本通过相对路径链接导读, 通用实现只在 [`../scripts/`](../scripts/README.md) 维护一份:

- [共享脚本总览与用法](../scripts/README.md)
- [audio_io.py](../scripts/audio_io.py), [audio_features.py](../scripts/audio_features.py), [beat_grid.py](../scripts/beat_grid.py): `analyze_audio.py` 通过相对路径导入
- [artifact_zip.py](../scripts/artifact_zip.py): `build_package.py` 通过相对路径导入

## GitHub Actions 工作流(未启用)

本项目不托管 GitHub 仓库。