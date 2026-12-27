# analysis 说明

> 本目录保存 whatif 音频分析工程由脚本生成的派生数据与分析过程中的中间结果; CSV, JSON 与 Markdown 派生表随仓库入库, `*.npz` 与 `*.npy` 为可重建二进制, 被 `.gitignore` 忽略。全部派生数据均可由 `bash scripts/run_pipeline.sh` 从规范 BGM `agent-video-driver/templates/whatif/bgm/electrosouls.mp3` 重新生成。脚本直接写入本目录; 解码 PCM 缓存写入 `temp/`, 不进入版本库。

## 一、数据文件清单

| 文件 | 生成脚本 | 规模 | 内容说明 |
|:---:|:---:|:---:|:---:|
| `beat_eighths.csv` | `beat_features.py` | 867 行, 12 列 | 逐八分格特征主表, [音频节奏分析](../docs/audio-rhythm-analysis.md) 与 [卡点标注与分段](../docs/beat-annotations-and-segments.md) 的直接数据源 |
| `rms10ms.npz` | `beat_features.py` | 24,000 帧 | 10 ms 时域 RMS 包络与侧向包络, 电平与静默判定依据 |
| `sections.json` | `build_report_data.py` | 26 条 | 子段 S01-S26 统计, 对应 [卡点标注与分段](../docs/beat-annotations-and-segments.md) 的 3.2 节 |
| `grid_summary.json` | `build_report_data.py` | 1 条 | 网格原点, 八分周期, 拟合集中度 `score`, 残差中位 `median_residual_ms`, 起音峰数 `kept_peaks`, 取自 `grid.npz`; 流水线生成的 JSON, 随仓库入库, 重跑 `run_pipeline.sh` 可刷新 |
| `loudness.json` | 由 ffmpeg ebur128 实测 | 1 条 | 集成响度, LRA, 真峰与测量来源; 复现命令见文件 `note` 字段 |
| `bar_table.md` | `build_report_data.py` | 108 行 | 逐小节标注表, 对应 [卡点标注与分段](../docs/beat-annotations-and-segments.md) 第五节 |
| `section_table.md` | 报告整理中间稿 | 26 行 | 子段落总表, 对应 [卡点标注与分段](../docs/beat-annotations-and-segments.md) 的 3.2 节表格 |
| `state_segments.json` | `events.py` | 365 段 | 状态段序列 `[起点 s, 终点 s, 状态名]`, 状态名为 LOUD, LOW, MID, SIL |
| `grid.npz` | `grid_fit.py` | 网格参数 | 节拍网格参数与 867 个八分格序号与时间, 另含集中度, 残差中位与起音峰数; 可重建二进制, git 忽略 |
| `env.npz` | `tempo_fit.py` | 4 路包络 | 全频, 低频, 高频, 总包络与拟合速度, 周期, 相位; 可重建二进制, git 忽略 |
| `features.npz` | `explore_audio.py` | 18 个数组 | 频带通量, 能量, 频谱质心, RMS 与帧率; 可重建二进制, git 忽略 |
| `onsets_hi.npz` | `rhythm_inspect.py` | 82,673 帧 | 底鼓, 军鼓, 踩镲三路高频瞬态包络; 可重建二进制, git 忽略 |
| `eighth_drums.npz` | `pattern_scan.py` | 867 帧 | 逐八分格的底鼓, 军鼓, 踩镲判定结果; 可重建二进制, git 忽略 |
| `subkick.npy` | `kick_pattern.py` | 867 项 | 逐八分格低频子带底鼓强度; 可重建二进制, git 忽略 |

## 二、字段说明

### 2.1 beat_eighths.csv

| 列名 | 含义 |
|:---:|:---:|
| `k` | 八分格序号, 从 0 起, 共 867 格 |
| `t` | 该八分格起点, 单位秒 |
| `rms_db` | 该八分格 STFT 幅度换算的分贝相对值, 只用于同口径比较, 不作为 dBFS 引用 |
| `e_sub` | 20-80 Hz 子低频能量 |
| `e_bass` | 80-200 Hz 低频能量 |
| `e_lowmid` | 200-600 Hz 中低频能量 |
| `e_mid` | 600-2500 Hz 中频能量 |
| `e_highmid` | 2500-6000 Hz 中高频能量 |
| `e_high` | 6000-11000 Hz 高频能量 |
| `low_frac` | 20-200 Hz 占 20 Hz-11 kHz 能量比 |
| `high_frac` | 2500 Hz 以上占 20 Hz-11 kHz 能量比 |
| `side_ratio` | 侧向能量与中置能量之比, 反映声场宽度 |

### 2.2 sections.json

每条包含 `code` 子段编号, `name` 段落名, `macro` 所属宏观段, `bar_start` 与 `bar_end` 起止小节, `t0` 与 `t1` 起止秒, `dur` 时长, `mean_db` 平均电平 dBFS, `peak_db` 峰值 dBFS, `min_db` 最低 dBFS, `low_pct` 低频占比, `high_pct` 高频占比, `side` 侧向比, `bar_rms_db` 小节相对电平, `n_eighth` 包含的八分格数。

- `n_eighth` 按半开时间窗口 (含 0.01 s 边界余量) 统计; 网格共 867 格, 其中 864 格对齐 108 个小节, 末尾 3 格为收尾静默格。末段 S26 的窗口纳入尾部 2 个静默格, 故各段 `n_eighth` 合计 866, 与 CSV 867 行相差 1, 属尾部边界取舍, 不影响段落电平与频段占比统计。

### 2.3 其他二进制数据

| 文件 | 键与形状 | 说明 |
|:---:|:---:|:---:|
| `grid.npz` | 标量 `t0`, `T8`, `k0`, `score`, `median_residual_ms`, `kept_peaks`; 数组 `ks` (867,), `ts` (867,) | 网格原点与八分周期由拟合结果落盘, 不写死; 集中度, 残差中位与起音峰数随拟合一并保存 |
| `rms10ms.npz` | `t` (24000,), `db` (24000,), `side` (24000,) | 10 ms 步长, `db` 为 dBFS, `side` 为侧向包络 |
| `env.npz` | `env`, `env_bass`, `env_high`, `env_all` 各 (20665,), `bpm`, `period`, `ph_abs` 标量 | 特征帧率约 86.13 fps, 供速度拟合与相位核对 |
| `features.npz` | 18 个键, 序列长度 (20665,) | 频带通量 `flux_*`, 频带能量 `be_*`, `energy_db`, `centroid`, `rms`, `t`, `fps` |
| `onsets_hi.npz` | `kick`, `snare`, `hat` 各 (82673,), `fps` | 44.1 kHz 高时间分辨率瞬态包络, 供网格拟合 |
| `eighth_drums.npz` | `k`, `t`, `kick`, `snare`, `hat` 各 (867,) | 逐八分格三路鼓点判定 |
| `subkick.npy` | 形状 (867,) | 逐八分格低频底鼓强度, 由 `numpy.save` 直接输出 `.npy` |

## 三、复现与校验

- 全部文件可由 `bash scripts/run_pipeline.sh` 重建; 在原始音频不变的前提下, 重跑结果与当前 CSV, JSON 与 Markdown 派生表一致; 二进制快照由 numpy 重写, 键结构以最新一次落盘为准。
- `analysis/bar_table.md` 与 `analysis/sections.json` 为 [卡点标注与分段](../docs/beat-annotations-and-segments.md) 的数据底稿; 若更换音频, 需先重跑流水线, 再同步更新报告表格。
- `temp/` 中仅保留由规范 MP3 解码的 `mono22k.f32` 与 `stereo44k.f32`, 可由 `scripts/prepare_audio.sh` 重建, 不随包分发。

## 四、research 调研底稿

`research/` 子目录保存 2026-12-21 抖音站内检索与公开网页检索阶段产生的原始调研笔记, 随仓库入库。[抖音话题调研](../docs/douyin-topic-research.md) 与 [BGM 与卡点习惯](../docs/bgm-beat-sync-patterns.md) 中的样本, 链接, 点赞评论与背景材料取自该目录。

| 文件 | 内容 |
|:---:|:---:|
| [`research/research-topics.md`](./research/research-topics.md) | 三话题汇总调研笔记, 含样本清单, 标题与标签公式, 时间线, 背景与风险 |
| [`research/bgm.md`](./research/bgm.md) | 「假如系列 BGM」与 ELECTROSOULS 的曲源辨析, 别称迁移与版本线索 |
| [`research/europe.md`](./research/europe.md) | 「假如欧洲突然统一」样本记录, 抽帧观察与叙事结构 |
| [`research/china.md`](./research/china.md) | 中国时空穿越族样本记录, 节点选择与情绪落点 |
| [`research/context.md`](./research/context.md) | 话题生态, 平台活动, 同类内容与监管背景资料 |
| [`research/own-retrieval.md`](./research/own-retrieval.md) | 主控直接检索的原始命中记录, 含查询词与返回摘要 |
| [`research/README.md`](./research/README.md) | 调研底稿说明与使用注意 |

- 点赞数与评论数为 2026-12-21 检索时点快照, 不同查询之间可能有小幅浮动。
- 笔记内逐条区分工具事实与推断; 报告采用时以标注为准, 不把推断当作平台或作者自述。
- 外部链接与平台页面可能随时间变化或失效; 引用前建议重新核对。
- `research/` 为原始底稿, 内容不在脚本流水线中刷新; 若重新调研, 建议新建版本或直接更新本目录并同步报告。