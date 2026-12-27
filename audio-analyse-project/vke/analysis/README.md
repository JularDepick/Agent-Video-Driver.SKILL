# analysis 说明

> 本目录保存 vke 音频分析工程由 `scripts/analyze_audio.py` 生成的派生数据与图表, 随仓库入库。全部文件均可由 `python scripts/analyze_audio.py` 从规范 BGM `agent-video-driver/templates/vke/bgm/we-never.mp3` 重新生成。

## 一、文件清单

| 文件 | 生成脚本 | 格式 | 规模 | 关键字段 | 对应文档 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| `beats.csv` | `analyze_audio.py` | CSV, UTF-8, LF | 301 行, 7 列 | `beat_k`, `bar`, `beat_in_bar`, `time_s`, `mmss`, `section`, `is_downbeat` | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md), [逐拍分段标注](../docs/we-never-beat-segments.md) |
| `bar_features.csv` | `analyze_audio.py` | CSV, UTF-8, LF | 76 行, 15 列 | `bar`, `start_s`, `end_s`, `section`, `rms_db`, `low_db`, `mid_db`, `presence_db`, `high_db`, `air_db`, `centroid_hz`, `perc_kick_p95`, `perc_clap_p95`, `perc_hat_p95`, `is_fill_bar` | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |
| `drum_hits.csv` | `analyze_audio.py` | CSV, UTF-8, LF | 1157 行, 10 列 | `instrument`, `time_s`, `bar`, `pos16_exact`, `pos16`, `beat_float`, `strength_db`, `prominence_db`, `section`, `is_fill_bar` | [逐拍分段标注](../docs/we-never-beat-segments.md) |
| `segments.json` | `analyze_audio.py` | JSON, UTF-8, 2 空格缩进 | 顶层 `meta`, `sections`, `key_points` | 速度, 网格, 调性线索, 分段与关键点 | [逐拍分段标注](../docs/we-never-beat-segments.md) |
| `summary.json` | `analyze_audio.py` | JSON, UTF-8, 2 空格缩进 | 顶层 `file`, `tempo`, `loudness`, `key`, `sections`, `fill_bars`, `silence_gaps`, `hit_counts`, `pos16_tally`, `fill_roll_positions`, `bar_duration_check` | 元数据, 响度, 调性, 鼓点统计与网格校验 | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |
| `figures/overview.png` | `analyze_audio.py` | PNG | 5 张图表之一 | 全曲结构总览 | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |
| `figures/bar-structure.png` | `analyze_audio.py` | PNG | 5 张图表之一 | 逐小节响度与结构 | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |
| `figures/drum-pattern.png` | `analyze_audio.py` | PNG | 5 张图表之一 | 主律动鼓型热力图 | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |
| `figures/zoom-bars-9-12.png` | `analyze_audio.py` | PNG | 5 张图表之一 | 小节 9-12 时频图与逐拍网格 | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |
| `figures/breakdown.png` | `analyze_audio.py` | PNG | 5 张图表之一 | 间奏与回归放大 | [音频鼓点与节奏分析](../docs/audio-rhythm-analysis.md) |

## 二、格式与口径

- CSV 使用 UTF-8 无 BOM, LF 换行, 首行字段名, 逗号分隔; 时间单位统一为秒, 保留两位至四位小数。
- JSON 使用 UTF-8 无 BOM, 2 空格缩进, 末尾换行; 键名为英文 snake_case, 不得出现 NaN 或 Infinity。
- 图表统一放在 `figures/` 下, 文件名使用英文小写 kebab-case, 不加前导编号; 图表坐标和时间轴以秒为单位。
- 所有派生数据均可由 `analyze_audio.py` 重建; 若替换 BGM 或通过 `BGM_SRC` 更换音频, 需重跑脚本并核对字段规模与报告表格。